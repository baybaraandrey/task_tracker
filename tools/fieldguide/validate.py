"""Release invariants, checked without a network connection."""
import hashlib
import re
import unicodedata

ANCHORS = dict(zip(range(1, 11), [
    'Jellyfish', 'Sea star', 'Moon snail', 'Seahorse', 'Sea urchin', 'Clownfish', 'Sea turtle',
    'Hermit crab', 'Mantis shrimp', 'Octopus']))
ANCHORS.update(zip(range(100, 901, 50), [
    'Giant clam', 'Anglerfish', 'Giant squid', 'Axolotl', 'Eurasian otter', 'Dragonfly',
    'Orchid mantis', 'Fly agaric', 'Giant sequoia', 'Panther chameleon', 'Komodo dragon',
    'Peregrine falcon', 'Golden eagle', 'Gray wolf', 'African savanna elephant',
    'Emperor penguin', 'Tardigrade']))
ANCHORS.update({901: 'Glasswing drifter', 950: 'Aurora grazer', 999: 'Star weaver', 1000: 'Alien'})
RIGHTS = {'CC0 1.0': 'publicdomain/zero/1.0/', 'CC BY 4.0': 'licenses/by/4.0/',
          'CC BY-SA 4.0': 'licenses/by-sa/4.0/'}


def normalize(name):
    return ''.join(c for c in unicodedata.normalize('NFKD', name).casefold() if c.isalnum())


def validate(rows):
    if len(rows) != 1000:
        raise ValueError('Expected 1,000 levels')
    for key, subset in (('name', rows), ('id', rows), ('taxon', rows[:900]),
                        ('scientific', rows[:900]), ('photo', rows[:900]), ('sha256', rows)):
        if len(set(normalize(str(r[key])) for r in subset)) != len(subset):
            raise ValueError('Duplicate '+key)
    if len({r['collection'] for r in rows}) != 10:
        raise ValueError('Expected ten collections')
    for n, r in enumerate(rows, 1):
        def require(ok, field):
            if not ok:
                raise ValueError(f'Level {n} / {field}')
        require(type(r['level']) is int and r['level'] == n, 'level')
        require(r['name'] == ANCHORS.get(n, r['name']), 'landmark')
        require(r['collection'] == rows[(n-1)//100*100]['collection'], 'collection')
        require(r['portrait'] == f'{n:04}.webp' and r['thumb'] == f'{n:04}-sm.webp', 'unsafe path')
        for field in ('name','creator','source','alt','attribution','description','changes','collection','trait'):
            require(r.get(field,'').strip(), field)
        require(r['license'] in RIGHTS and r['rights'] == 'https://creativecommons.org/'+RIGHTS[r['license']], 'rights')
        require(re.fullmatch('[0-9a-f]{64}',r['sha256']), 'digest')
        if n <= 900:
            require(r['origin']=='Earth' and r['status']=='ACCEPTED' and r['authority'].startswith(r['scientific']), 'taxon')
            require(isinstance(r['taxon'],int) and r['id']==f"earth-{r['taxon']}", 'identity')
            require(r['verification']==f"https://www.gbif.org/species/{r['taxon']}", 'GBIF')
            require(r['source']==f"https://www.inaturalist.org/photos/{r['photo']}", 'source')
            require(re.fullmatch(r'https://inaturalist-open-data\.s3\.amazonaws\.com/photos/'
                                 +str(r['photo'])+r'/medium\.(jpe?g|png|webp)?', r['download'], re.I), 'download')
        else:
            require(r['origin']=='Fiction' and r['habitat'] and r['id']==f'veil-{n}', 'fiction')
            require(not {'taxon','scientific','verification'}.intersection(r), 'fictional taxonomy')
            require(r['source']=='tools/fieldguide/beyond.py', 'vector')
    fingerprint = '\n'.join(f"{r['level']} {r['id']} {r['name']}" for r in rows)
    if hashlib.sha256(fingerprint.encode()).hexdigest() != 'e08b1ffe741078b457583abb8abc44866777dcf814ba657adabb5bfeaa8dcb34':
        raise ValueError('Published identities changed')
