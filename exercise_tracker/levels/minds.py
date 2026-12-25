"""Immutable editorial collection. The learner's only discovery ledger is creature_discovery."""
from functools import cache
import json
from pathlib import Path
from typing import TypedDict

from .scoring import CAP

ROOT = Path(__file__).parent
VERSION = "minds-v1"
RARITIES = dict(Common=400, Uncommon=250, Rare=170, Epic=100, Legendary=60, Mythical=20, Unique=1)
CATEGORIES = ("Comics", "Animation", "Other fiction", "History", "Original")
SKILLS = ("Logic", "Mathematics", "Science", "Engineering", "Creativity", "Strategy")


class Character(TypedDict):
    id: str
    level: int
    name: str
    aliases: list[str]
    category: str
    source: str
    continuity: str
    reference: str
    epithet: str
    ability: str
    band: str
    rarity: str
    milestone: bool
    preview: str
    profile: str
    placement: str
    challenge: str
    scores: list[int]


@cache
def catalog() -> list[Character]:
    rows = json.loads((ROOT / f"{VERSION}.json").read_text())
    if [r["level"] for r in rows] != list(range(CAP + 1)):
        raise ValueError("Incomplete character catalog")
    return rows


@cache
def art():
    return json.loads((ROOT / f"{VERSION}-art.json").read_text())


@cache
def milestones():
    return tuple((r["level"], r["name"]) for r in catalog() if r["milestone"] and r["level"])


def card(n, *, compact=False):
    if not 0 <= n <= CAP:
        raise ValueError("Unknown character level")
    row = catalog()[n]
    portrait = art().get(str(n))
    if compact:
        row = {k: row[k] for k in ("level", "name", "source", "category", "rarity", "aliases", "continuity")}
        if portrait:
            portrait = {k: portrait[k] for k in ("thumb", "alt")}
    return dict(row, art=portrait)


def validate(rows):
    """Check the editorial release, including shared names with reviewed disambiguation."""
    from collections import Counter, defaultdict
    import re
    import unicodedata

    def normal(text):
        return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", text.casefold()))

    def require(ok, detail):
        if not ok:
            raise ValueError(f"Invalid character catalog: {detail}")

    shared = {"madhatter", "greenlantern", "hawkeye", "antman", "greenarrow", "spiderman",
              "robin", "batgirl", "flash", "hulk", "steel", "reedrichards", "misterfantastic", "nova"}
    identities = defaultdict(set)
    require(len(rows) == CAP+1, "length")
    for n, r in enumerate(rows):
        require(set(r) == Character.__required_keys__ and r["level"] == n, n)
        require(r["category"] in CATEGORIES and r["id"].startswith(VERSION+"/"), n)
        require(type(r["milestone"]) is bool and type(r["level"]) is int, n)
        require(isinstance(r["aliases"], list) and isinstance(r["scores"], list), n)
        require(len(r["scores"]) == 6 and all(type(s) is int and 0 <= s <= 100 for s in r["scores"]), n)
        for key in r.keys() - {"level", "scores", "milestone", "aliases"}:
            require(isinstance(r[key], str) and r[key].strip(), (n, key))
        for text in ("placement", "profile"):
            require(25 <= len(r[text].split()) <= 55, (n, text))
        for name in (r["name"], *r["aliases"]):
            require(isinstance(name, str) and normal(name), n)
            identities[normal(name)].add(n)
    for key in ("id", "name", "profile", "placement", "challenge"):
        require(len({normal(row[key]) for row in rows}) == len(rows), key)
    require({key for key, levels in identities.items() if len(levels) > 1} == shared, "shared titles")
    require(identities["reedrichards"] == {725, 890}, "Reed Richards")
    require(Counter(r["rarity"] for r in rows) == RARITIES, "rarities")
    require(rows[-1]["rarity"] == "Unique", "final reward")
    for n in (475, 500, 560, 690):
        require(rows[n]["rarity"] == "Legendary", n)
