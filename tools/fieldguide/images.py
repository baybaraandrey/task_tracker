"""Offline validation and thumbnail production. Run with system Python and Pillow."""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'exercise_tracker/static/creatures'
DATA = ROOT / 'exercise_tracker/levels'
CACHE = ROOT / 'runtime/field/photo'
SHEETS = CACHE.parent / 'sheets'
SIZES = {'thumb': 96, 'portrait': 384}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(record):
    source = CACHE / str(record['photo'])
    if not source.exists():
        with urlopen(record['download'], timeout=35) as response:
            raw = response.read(8_000_000)
        if digest(raw) != record['sha256']:
            raise ValueError('Source changed, review manually')
        source.write_bytes(raw)
    if digest(source.read_bytes()) != record['sha256']:
        raise ValueError('Cached original differs')
    with Image.open(source) as original:
        photo = ImageOps.exif_transpose(original).convert('RGB')
    # Limit the crop for wide frames. Preserve the full subject for panoramas.
    crop = record.get('crop')
    if crop:
        photo = photo.crop(crop)
    for key, size in SIZES.items():
        frame = ImageOps.contain(photo, (size, size), Image.Resampling.LANCZOS)
        if not crop:
            ratio = min(1.22, size / min(frame.size))
            frame = ImageOps.contain(photo, (round(size*ratio),)*2, Image.Resampling.LANCZOS)
        color = photo.resize((1, 1)).getpixel((0, 0))
        square = Image.new('RGB', (size, size), tuple(v*2//3 for v in color))
        square.paste(frame, tuple((size-d)//2 for d in frame.size))
        dest = ART / record[key]
        tmp = dest.with_suffix('.tmp')
        square.save(tmp, format='WEBP', quality=85, method=4)
        tmp.replace(dest)


def sheet(records, number):
    SHEETS.mkdir(parents=True, exist_ok=True)
    out = Image.new('RGB', (1100, 1180), '#142336')
    draw = ImageDraw.Draw(out)
    for index, row in enumerate(records):
        x, y = 110*(index % 10), 118*(index//10)
        try:
            with Image.open(ART / row['thumb']) as pic:
                out.paste(pic, (x+6, y+1))
        except (KeyError, OSError):
            pass
        draw.text((x+7, y+99), str(row['level']), fill='white')
    out.save(SHEETS / f'{number}.jpg', quality=90)


def decoded(path, size):
    with Image.open(path) as pic:
        if pic.size != (size, size) or pic.format != 'WEBP':
            raise ValueError(f'Expected square WebP {size}px')
        rgb = pic.convert('RGB')
        exact = digest(rgb.tobytes())
        cells = rgb.convert('L').resize((9, 8), Image.Resampling.LANCZOS).tobytes()
        dhash = int(''.join('1' if cells[i] > cells[i+1] else '0'
                            for i in range(72) if i % 9 != 8), 2)
        return exact, dhash


def audit(records):
    missing, flags, duplicates = [], [], []
    total = 0
    for key, size in SIZES.items():
        seen, hashes = {}, {}
        for row in records:
            n = row['level']
            try:
                path = ART / row[key]
                exact, value = decoded(path, size)
                total += path.stat().st_size
            except (OSError, ValueError, KeyError) as exc:
                missing.append((n, key, str(exc)))
                continue
            if exact in seen:
                duplicates.append((n, seen[exact], key))
            seen[exact] = n
            if key == 'portrait':
                for other, old in hashes.items():
                    distance = (value ^ old).bit_count()
                    if distance <= 7:
                        flags.append([other, n, distance])
                hashes[n] = value
    return dict(bytes=total, missing=missing, duplicates=duplicates, near=flags)


def rebuild(record):
    try:
        prepare(record)
    except Exception as exc:
        print(record['level'], str(exc))
        return record['level']


if __name__ == '__main__':
    rows = json.loads((DATA / 'creatures-v1.json').read_text())
    from validate import validate
    validate(rows)
    failed = []
    if '--restore' in sys.argv:
        CACHE.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(4) as pool:
            failed = list(filter(None, pool.map(rebuild, rows[:900])))
    for i in range(10):
        sheet(rows[i*100:i*100+100], i+1)
    result = audit(rows)
    print(json.dumps(dict(result, failed=failed)))
    sys.exit(bool(failed or result['missing'] or result['duplicates']))
