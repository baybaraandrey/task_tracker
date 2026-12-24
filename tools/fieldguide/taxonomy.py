"""Recheck the pinned Earth identities without reordering or updating any rewards."""
import json
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from images import CACHE, DATA
from validate import validate


def confirm(row, match):
    return (match.get("usageKey") == row["taxon"]
            and match.get("canonicalName") == row["scientific"]
            and match.get("status") == "ACCEPTED"
            and match.get("rank") == "SPECIES"
            and match.get("matchType") == "EXACT")


def lookup(row, directory):
    query = urlencode({"name": row["scientific"]})
    path = directory / f"{row['taxon']}.json"
    if path.exists():
        return json.loads(path.read_text())
    request = Request("https://api.gbif.org/v1/species/match?" + query,
                      headers={"User-Agent": "ExerciseTrackerFieldGuide/1.0"})
    with urlopen(request, timeout=25) as response:
        match = json.load(response)
    path.write_text(json.dumps(match))
    return match


if __name__ == "__main__":
    rows = json.loads((DATA / "creatures-v1.json").read_text())
    validate(rows)
    directory = CACHE.parent / "recheck"
    directory.mkdir(parents=True, exist_ok=True)
    issues = []
    for row in rows[:900]:
        try:
            match = lookup(row, directory)
            if not confirm(row, match):
                issues.append((row["level"], row["scientific"], match.get("status")))
        except (OSError, ValueError) as exc:
            issues.append((row["level"], str(exc)))
    print(json.dumps({"verified": 900-len(issues), "review": issues}))
    sys.exit(bool(issues))
