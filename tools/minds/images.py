"""Build to a staging area only. Pinned source bytes and offline release audit."""
import json
import sys
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageOps

from tools.fieldguide.images import ROOT, SIZES, decoded, digest

DATA = ROOT / "exercise_tracker/levels"
ART = ROOT / "exercise_tracker/static/minds"
CACHE = ROOT / "runtime/minds"
MANIFEST = DATA / "minds-v1-art.json"
REVIEW = Path(__file__).with_name("review.json")


def check(n, row):
    if not 0 <= n <= 1000 or any(row.get(k) != f"{n}-{v}.webp" for k, v in SIZES.items()):
        raise ValueError(f"Invalid portrait path for {n}")
    for key in ("creator", "alt", "license", "source", "changes", "sha256"):
        if not row.get(key):
            raise ValueError(f"Missing {key} at {n}")
    if n == 575 and not row.get("notice"):
        raise ValueError("Missing LANL notice")


def build(n, row):
    check(n, row)
    raw = CACHE / "raw" / str(n) if n != 1000 else Path(__file__).with_name("ultimate-mind.png")
    raw.parent.mkdir(parents=True, exist_ok=True)
    if not raw.exists():
        url = urlsplit(row["download"])
        if url.scheme != "https" or url.hostname not in {
            "upload.wikimedia.org", "thumb.wikimedia.org", "www.gutenberg.org"
        }:
            raise ValueError("Unexpected download host")
        with urlopen(row["download"], timeout=45) as response:
            data = response.read(60_000_000)
        if digest(data) != row["sha256"]:
            raise ValueError(f"Changed source at {n}")
        raw.write_bytes(data)
    if digest(raw.read_bytes()) != row["sha256"]:
        raise ValueError(f"Unexpected original at {n}")
    dest = CACHE / "build"
    dest.mkdir(exist_ok=True)
    with Image.open(raw) as source:
        im = ImageOps.exif_transpose(source).convert("RGB")
    if row["crop"]:
        cx, cy, proportion = row["crop"]
        w, h = im.size
        side = round(min(w, h)*proportion)
        x = max(0, min(w-side, round(cx*w-side/2)))
        y = max(0, min(h-side, round(cy*h-side/2)))
        im = im.crop((x, y, x+side, y+side))
    for key, size in SIZES.items():
        im.resize((size, size), Image.Resampling.LANCZOS).save(dest / row[key], quality=86)


def audit(records, folder=ART):
    seen, hashes, files, near = {}, {}, {}, []
    sheet = Image.new("RGB", (1080, 120*((len(records)+9)//10)), "#172635")
    draw = ImageDraw.Draw(sheet)
    for i, (key, row) in enumerate(records.items()):
        n = int(key)
        check(n, row)
        for field, size in SIZES.items():
            file = folder / row[field]
            if file.is_symlink():
                raise ValueError("Unexpected symlink")
            exact, dhash = decoded(file, size)
            if exact in seen:
                raise ValueError(f"Duplicate artwork at {n} and {seen[exact]}")
            seen[exact] = n
            files[file.name] = digest(file.read_bytes())
            if field == "portrait":
                for other, value in hashes.items():
                    distance = (dhash ^ value).bit_count()
                    if distance <= 7:
                        near.append([other, n, distance])
                hashes[n] = dhash
            else:
                x, y = i % 10 * 108, i // 10 * 120
                with Image.open(file) as pic:
                    sheet.paste(pic, (x+6, y))
                draw.text((x+8, y+98), str(n), fill="white")
    if set(files) != {f.name for f in folder.glob("*.webp")}:
        raise ValueError("Unlisted image files")
    CACHE.mkdir(parents=True, exist_ok=True)
    sheet.save(CACHE / "portraits.jpg", quality=95)
    return dict(near=near, files=files, bytes=sum((folder / f).stat().st_size for f in files))


if __name__ == "__main__":
    manifest = json.loads(MANIFEST.read_text())
    if "--build" in sys.argv:
        for k, item in manifest.items():
            build(int(k), item)
        result = audit(manifest, CACHE / "build")
        (CACHE / "review.json").write_text(json.dumps(result, indent=2)+"\n")
    else:
        result = audit(manifest)
        if result != json.loads(REVIEW.read_text()):
            raise ValueError("Image release differs from review")
    print(len(manifest), "portraits", result["bytes"], "bytes", result["near"], "near pairs")
    if "--strict" in sys.argv and set(map(int, manifest)) != set(range(1001)):
        sys.exit("Incomplete artwork. See AI/MISSING_PORTRAITS.md")
