# Creature collection · v1

Open **Statistics → My collection**. The current portrait follows global practice XP. Each new discovery stays in the gallery if a correction lowers the current level. A later return to that level won't announce it again. Route filters change the remaining work, never the creature assigned to a level. Browsing and planned scenarios are read-only. There is no evolution, intelligence or population ranking.

The gallery opens on the current group of 100, with 20 cards per page. Search by level or display name across all groups, or narrow by collection and status. Selecting a creature opens that level on the path. Use **Current** to return. Only **Pin goal** changes a goal. The portrait opens the full local picture. **Field notes & credit** gives the attribution and source links. The last group is entirely fictional.

## Release evidence

| Check | Result |
| --- | --- |
| Levels | 1,000 consecutive, Jellyfish to Alien |
| Earth | 900 distinct accepted GBIF species IDs and 900 distinct iNaturalist photo IDs |
| Fiction | 100 original vector compositions in ten imagined environments |
| WebP | 1,000 distinct 384 px portraits and 1,000 distinct 96 px thumbnails |
| Combined WebP size | 29,180,390 bytes |
| Missing, undecodable or identical pictures | 0 |
| Review | All ten sheets inspected, 52 close pairs reviewed, all fictional, 0 unresolved |
| Photo licenses | 78 CC0 1.0, 573 CC BY 4.0, 249 CC BY-SA 4.0, 0 unresolved |

The [versioned catalog and provenance](../exercise_tracker/levels/creatures-v1.json) pins the name, level, identity, scientific authority, trait, accessibility text, source link, attribution, rights, changes, original digest and local file names. The [review log](../tools/fieldguide/review.json) pins every encoded file and lists pairs by level and 64-bit difference-hash distance. Distances up to seven trigger review. The most similar pair, 904 and 944, shares a stilt body plan. The number of crown rods, legs' stance and proportions differ. The fictional set deliberately shares anatomical families.

The Earth selection uses exact accepted species matches from the [GBIF species API](https://techdocs.gbif.org/en/openapi/v1/species), excluding synonyms, fuzzy matches and higher ranks. The source images come from [iNaturalist licensed open data](https://www.inaturalist.org/pages/developers). Each selected photo carries its own license and attribution. The [iNaturalist license mapping](https://github.com/inaturalist/inaturalist/blob/main/app/models/shared/license_module.rb) supplies the versioned license links. Keep the catalog and credits with the images when redistributing. Both renditions retain the source license, including [ShareAlike](https://creativecommons.org/licenses/by-sa/4.0/) where applicable. Original fictional drawings are marked CC0. The contact sheets are build outputs under the ignored runtime directory. A few rare organisms, including the giant squid, are represented by specimens. Visual review checks presentation and apparent subject, and relies on the source identifications for species.

Screenshots use an isolated fixture with 29 solves and three pending exercises. They show the [current and next portraits](screenshots/v3/strip.png), [Level 9 unlock](screenshots/v3/unlock.png), [light gallery](screenshots/v3/gallery.png), [first fictional level on mobile](screenshots/v3/901.png) and [final Alien](screenshots/v3/1000.png).

## Database

The application has one learner per installation. The discovery key is the existing learner row and the level. Migration `3c5fdc89ad45` follows `c8ae41dc920b`. It copies the practice-v1 thresholds, initializes an incremental XP total from active credits and inserts discoveries through the current actual level. A null discovery date denotes an opening entry. No past date is invented. Credit triggers update the derived total and record every newly reached level in the same SQLite transaction. The planner still uses the original ledger. Historical revaluation applies decreases first to avoid a transient peak. The existing random-picker history reset has no effect on practice. A fresh database starts at Jellyfish.

Back up before upgrading. Use an unused backup name and the project's virtual environment.

```sh
.venv/bin/python -m flask --app run.py practice-check --dry-run --backup "instance/backups/pre-v3-$(date +%Y%m%d-%H%M%S).db"
.venv/bin/python -m flask --app run.py db upgrade
.venv/bin/python -m flask --app run.py practice-check
```

Restart the app after upgrading. To roll back, stop writes, back up the current database, run `.venv/bin/python -m flask --app run.py db downgrade c8ae41dc920b` with the V3 code available, then run the matching V2 app. Downgrading drops the V3 tables and triggers, including the permanent discovery history. Reapplying the migration can reconstruct only the then-current level.

## Reproduce and verify

Normal use needs only the shipped assets and app server. No external API, generator or download is needed for the collection. Explicitly opening a source or license link takes the learner outside the app. The exercise editor's existing MathJax CDN is separate.

Run checks from the repository root. Pillow with WebP is used for build and test work. Chromium is optional for screenshots. The image audit checks both decoded RGB data and a downsampled luminance fingerprint.

```sh
.venv/bin/python tools/fieldguide/images.py
.venv/bin/python -m pytest -q
mkdir -p runtime/field/screens
BROWSER_OUTPUT=runtime/field/screens BROWSER_TESTS=1 .venv/bin/python -m pytest -q tests/test_collection_browser.py tests/test_levels_browser.py
```

To rebuild, work in a separate copy with the released manifest. Keep the shipped WebPs for comparison. The original rendering used Debian system Python, Pillow 11.1.0, librsvg 2 and Cairo. Other encoder versions can produce different bytes. The review checksums intentionally detect this.

```sh
python3 tools/fieldguide/beyond.py
python3 tools/fieldguide/images.py --restore
python3 tools/fieldguide/taxonomy.py
```

- The vector generator draws only local primitives. To resume a subset, run e.g. `python3 tools/fieldguide/beyond.py 950 1000` and then `python3 tools/fieldguide/beyond.py --manifest-only`. The first 900 identities are preserved.
- The photo step caches downloads in `runtime/field/photo`, checks the original SHA-256 before use and refuses replacements. Rerun after interruption. The JSON report identifies failed and missing levels. Inspect `runtime/field/sheets/1.jpg` through `10.jpg` and all flagged pairs.
- The optional taxonomy check reads cached GBIF responses under `runtime/field/recheck` or fetches them on a cache miss. Use a fresh build directory for a new check. Differences are reported without remapping learners.
- Review every difference against the released file, sources and license before updating any review checksum. The validator also pins a digest of the ordered identities and display names. Never regenerate by sorting or resampling a live species list.
