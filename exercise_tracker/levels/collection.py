"""Pinned field guide. Discovery is separate from the read-only catalog."""
from functools import cache
import json
from pathlib import Path

from flask import session

from .discovery import highest
from .scoring import CAP


@cache
def catalog():
    return json.loads(Path(__file__).with_name("creatures-v1.json").read_text())


def creature(n):
    if not 1 <= n <= CAP:
        raise ValueError("Unknown level")
    return catalog()[n-1]


def guide(path):
    current = path["level"]
    count = highest()
    start = (current-1)//100*100+1
    return dict(current=creature(current), following=creature(current+1) if current < CAP else None,
                count=count, progress=min(100, count-start+1), start=start,
                groups=[row["collection"] for row in catalog()[::100]],
                initial=[creature(n) for n in sorted({current, min(current+1, CAP), path["target"]})])


def celebrate(before, after, xp=None):
    if after > before:
        session["collection_award"] = [before+1, after, xp]


def announcement():
    crossed = session.pop("collection_award", None)
    if crossed:
        first, last, xp = crossed
        return dict(first=first, last=last, xp=xp, count=last-first+1, creature=creature(last))
