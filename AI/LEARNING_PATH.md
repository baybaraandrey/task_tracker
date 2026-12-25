# Learning path guide

Open **Statistics → Learning path** to see the current level, weighted XP, progress to the next threshold and the current and next reward pairs. **Overview** shows all 1,000 levels. The solid line shows earned progress and the dashed line marks future thresholds.

[Desktop screenshot](screenshots/v4/desktop.png) · [Narrow screenshot](screenshots/v4/mobile.png)

See [paired rewards](screenshots/minds/paired.png) for the current layout. The screenshots above show the earlier creature-only dashboard.

## Explore levels

- Hover over the graph to preview a level. Click, tap, drag the slider or type a number to inspect a level and its creature. **Current** returns to the active level.
- **Pin goal** saves a selected future level. **Unpin** returns the default selection to the next level. Looking ahead never changes XP or discovers a creature.
- **Already counted** lists the exercises contributing to the selected interval. If a solve crossed a boundary, the detail shows how much of that award fell inside the interval.
- **Last solve** opens the latest dated exercise. **Level history** displays recorded end-of-day levels, including corrections, with undated opening credit listed separately.
- **My collection** opens the [field guide](COLLECTION.md) and [character gallery](INTELLECTUAL_UNIVERSE.md). Discoveries persist after a correction even if the active level goes down. Level 1,000 ends the collection. Additional solves still earn XP.

## Scores and history

The practice-v1 scale starts level L at `round(99900 × ((L − 1) / 999)^1.20)` XP. Progress within the level divides XP earned above its threshold by the distance to the next threshold. XP is an integer. Only the displayed percentage is rounded.

Marking an exercise solved for the first time records its award. Previously stored exercise overrides and chapter weights still apply, in that order, with a default of 10 XP. Unchecking a solve reverses its credit and rechecking restores the same amount once. Permanently deleting an exercise also deletes its associated credit and events.

**Exercise counts**, the heatmap and streaks use the current library and solve dates. The level graph uses the award ledger. The two charts can differ because exercises can have different weights and the ledger retains corrections. Earlier undated solves count toward XP and completion but do not create invented streak dates.

## Installation and verification

V4 requires no schema change for a V3 installation. Existing preferences and historical records remain in the database. The simplified view reads the goal and its acknowledgement, active credits and dated events. The collection uses the original discovery table.

For an older installation, back up uploads separately and use the [migration and recovery instructions](COLLECTION.md#database). Run `flask --app run.py practice-check` for a read-only check of credit totals, discovery history, foreign keys and SQLite integrity.

Run `python -m pytest -q` from the repository root in the virtual environment. With local Chromium, run `BROWSER_TESTS=1 python -m pytest -q tests/test_levels_browser.py tests/test_collection_browser.py`. Set `BROWSER_OUTPUT` to an existing directory to keep screenshots. Browser tests use disposable databases.
