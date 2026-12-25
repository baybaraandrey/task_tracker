# The Intellectual Universe · minds-v1

Open **Statistics → Learning path**. The [paired strip](screenshots/minds/paired.png) shows the current and next level. Select **Characters** above the detail card or in **My collection**. The browser remembers the tab for this single-learner installation. The choice does not sync across devices.

- Search by level (including 0), name, alias or universe. Exact identity matches take precedence over series titles. A shared name like Spider-Man can find more than one person. Pagination displays at most 20 entries.
- Select a character to explore the profile, six editorial ratings, unscored puzzle, later milestones and credits. Change tabs to see its creature. The prologue returns to the current creature. **Current** resets the preview. Only **Pin goal** changes the goal.
- **Continue** opens the first unsolved exercise in the most recently solved chapter, then the same book, then the library in display order. The count uses existing awarded weights on restored exercises and the practice weight view for new ones. If the remaining library cannot cover the gap, no count is shown. With a completed library, the last dated solve is available for review.
- Rankings reflect the characters’ approaches to problems. XP comes only from the existing exercise ledger. The ratings, rarity and optional puzzles have no effect on practice.

## Release contents

The [catalog](../exercise_tracker/levels/minds-v1.json) pins all 1,001 identities. The [milestone fixture](../tests/mind_milestones.json) contains the 70 required placements. The tests pin the ordered identity and rarity digest. Edit individual records with care and review any change to that digest. There is no runtime generation or random draw.

| Primary category | Cards |
| --- | ---: |
| Comics | 650 |
| Animation and anime | 200 |
| Other fiction | 100 |
| History | 50 |
| Exercise Tracker original | 1 |

| Rarity | Cards |
| --- | ---: |
| Common | 400 |
| Uncommon | 250 |
| Rare | 170 |
| Epic | 100 |
| Legendary | 60 |
| Mythical | 20 |
| Unique | 1 |

Reed Richards at 725 is the collaborative Earth-616 scientist. The Maker at 890 is the explicitly separate Earth-1610 Reed. Both are searchable as Reed Richards. Their approaches are illustrated by exploration of the Negative Zone and the development of the City, respectively. See [Mister Fantastic](https://en.wikipedia.org/wiki/Mister_Fantastic) and [the Maker](https://en.wikipedia.org/wiki/Maker_(Reed_Richards)).

### Editorial review

Profiles and placement paragraphs run 25–55 words each. The 70 specified placements and levels 1, 8 and 9 have individually composed long cards. Other entries have individually selected examples and epithets, with recurring language and puzzle patterns grouped by skill. These entries need a further editorial pass for variety. Ratings and cross-character comparisons are editorial judgements.

Cards include 182 work or context citations, 748 series-index links and 71 other links. A name match in a series index is a starting point for reading. It cannot establish every detail of a portrayal. Individual claim verification is incomplete. Representative checks across the six ranges include [Patrick’s wallet](https://www.nick.com/info-page/8hz5p5/patrick-star), [Clint Barton’s archery](https://en.wikipedia.org/wiki/Hawkeye_(Clint_Barton)), [Donatello’s machines](https://www.youtube.com/watch?v=lx50ObThNi0), [Tesla’s motor](https://teslasciencecenter.org/about-nikola-tesla/), [Tony Stark’s armour](https://en.wikipedia.org/wiki/Iron_Man), [the Maker](https://en.wikipedia.org/wiki/Maker_(Reed_Richards)) and [the Living Tribunal’s role](https://en.wikipedia.org/wiki/Living_Tribunal). The [original brief](CODEX_EXERCISE_TRACKER_LEVELS_V4%281%29.md) supplies the final concept.

### Artwork and rights

**72 of 1,001 portraits are included.** The [929 remaining cards](MISSING_PORTRAITS.md) have no cleared picture. They retain names, status, details and search. No stand-in image is used. The [art manifest](../exercise_tracker/levels/minds-v1-art.json) records the original, source page, creator, rights statement, input digest, crop and renditions. Keep the attribution notice for the LANL photograph at level 575 with every copy. The character references and art grants are separate.

The set includes 50 historical portraits, 15 [John Tenniel illustrations](https://www.gutenberg.org/ebooks/114), six illustrations of characters from the original Sherlock Holmes stories and one original illustration. The final design was created using built-in OpenAI ImageGen. See the [prompt](../tools/minds/ultimate-mind.txt), [master](../tools/minds/ultimate-mind.png) and [served portrait](../exercise_tracker/static/minds/1000-384.webp). Public-domain illustrations refer to their original portrayals. Some source scans are smaller than the 384 px output. The 144 square WebP files total 2,325,706 bytes. The [contact sheet](screenshots/minds/portraits.jpg) shows all released portraits. There were no identical decoded images or unresolved near pairs. All original [creature pictures and credits](COLLECTION.md) remain separate.

## Upgrade and testing

An installation with the creature ledger needs no migration. Each permanent discovery at levels 1–1,000 supplies both cards. Zombie is always available outside the ledger. A correction can change the active pair while previously reached cards remain available. A new database starts with one creature and two characters. For older versions use the [creature upgrade procedure](COLLECTION.md#database). No historical announcements are queued. Random history reset continues to affect only the picker.

The tracker supports one learner per database. Tests cover independent installations and recreation of a disposable database. This version adds no account system. The previous dashboard had already removed comparisons, scenarios, objectives and the earlier Continue link. Only the single study action was added back.

The [Donatello](screenshots/minds/donatello.png), [mobile Tesla](screenshots/minds/tesla.png), [filtered gallery](screenshots/minds/filtered.png), [unlock](screenshots/minds/discovery.png), [discovery review](screenshots/minds/review.png) and [final pair](screenshots/minds/final.png) screenshots use isolated test databases. The jump fixture batches normal credits then passes the before and after levels to the notification handler. A single ordinary exercise at level 418 cannot earn three levels under the existing weights. Offline browser checks keep the local Flask server running and disable external network access.

Run from the repository root. The project uses pytest with opt-in Chromium tests. There is no separate application bundler or configured lint task.

```sh
.venv/bin/python -m pytest -q
mkdir -p runtime/minds/screens
BROWSER_OUTPUT=runtime/minds/screens BROWSER_TESTS=1 .venv/bin/python -m pytest -q tests/test_levels_browser.py tests/test_collection_browser.py tests/test_minds_browser.py
.venv/bin/python -m compileall -q exercise_tracker migrations tests tools/minds
git diff --check
.venv/bin/python -m flask --app run.py practice-check --dry-run
python3 -m tools.minds.images
```

Use the system Python with Pillow and WebP for regeneration. The build caches originals in the ignored runtime directory, checks source digests and writes only to staging. It can resume after an interrupted download. A changed upstream file stops the build. Keep a copy of the current renditions and inspect the input, credits, contact sheet and every flagged pair before accepting any change. Different WebP encoder versions may produce different file digests.

```sh
python3 -m tools.minds.images --build
cmp runtime/minds/review.json tools/minds/review.json
```

The generated files are under `runtime/minds/build` and the contact sheet is `runtime/minds/portraits.jpg`. The strict full-art gate `python3 -m tools.minds.images --strict` exits unsuccessfully until every level has a cleared image.
