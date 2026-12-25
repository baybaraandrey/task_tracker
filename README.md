# Exercise Tracker

A compact local Flask application for tracking textbook exercise identifiers, solutions, uploaded images, and solved state. The data model is generic: subjects contain books, books contain chapters, and chapters contain exercises. It includes no textbook exercise statements or textbook images.

The **Random Exercise** page can draw up to 100 unused exercises from a subject, book, one chapter, or a selected group of chapters. Draw history persists in SQLite, preventing repeats across browser and server restarts until history is reset for the selected scope. Solved-state filtering is independent of random history.

The **History** page lists solved exercises in pages of 25, newest first. Filter by subject, book or chapter and select a column heading to sort. Click a row or press Enter or Space on its arrow to review saved images and notes. Click an image to zoom and press Escape to return. **Open** takes you to the editor. Marking an exercise unsolved removes it from history. Solving it again records a new completion time.

History examples with sample data show the [collapsed list](AI/screenshots/history/collapsed.png), [expanded review](AI/screenshots/history/expanded.png) and [mobile view](AI/screenshots/history/mobile.png).

## Requirements

- Python 3.11 or newer
- A current browser

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app run.py db upgrade
```

Start the local server with `flask --app run.py run` and open <http://127.0.0.1:5000>. Git tracks the SQLite database at `instance/tracker.db`. A fresh clone includes saved progress, solution text, draw history, and image filenames. The image files are excluded. Copy `instance/uploads/` separately to restore them.

Stop the app before staging database changes and ensure SQLite has no pending writes in a journal or WAL file. Run `git add instance/tracker.db` to include the latest state in your next commit. Back up local work before switching branches or replacing the database. Git cannot merge conflicting SQLite changes automatically.

The app has no login. Keep it on a trusted network. Running `python run.py` binds to all interfaces on port 5000. Set a persistent random `SECRET_KEY` in the server environment before sharing access. The default key is for local development only.

## Add content

Use **Subjects → Add subject**, then **Add Book**. Open a book to add chapters. Each chapter offers **Add one** and **Bulk add**; bulk input accepts identifiers separated by lines or commas. Identifiers are strings, so formats such as `2-1`, `F2-7`, and `3.14` are preserved.

The included JSON file contains fictional demo identifiers. Import it with:

```bash
flask --app run.py import-exercises data/sample_book.json
```

The import command creates or updates matching subject/book/chapter metadata, adds new identifiers, and safely skips identifiers already present in the same chapter. To import your own material, copy the structure of `data/sample_book.json`; only metadata and identifier strings are needed.

The supplied Hibbeler identifier outline can be imported idempotently with:

```bash
flask --app run.py import-hibbeler-outline hibbeler_15e_si_exercise_numbers.txt
```

A multi-subject seed using schema version 1 or 2 can be upserted with:

```bash
flask --app run.py import-combined-seed data/combined_seed_v2.json
```

The combined importer creates available subjects, books, and chapters, imports only explicitly listed identifiers, and leaves chapter-structure-only entries empty.

The original version 1 seed is available as `exercise_tracker_combined_seed.json`. Both seeds contain metadata and exercise identifiers only.

## Images and saved work

Exercise pages accept multiple PNG, JPG/JPEG, and WEBP images in one upload, with a 10 MB limit per image. Files receive unique stored names and live in `instance/uploads/exercises/`; original filenames are retained in SQLite. Solution text preserves line breaks and has a rendered LaTeX preview supporting `$...$`, `$$...$$`, `\(...\)`, and `\[...\]` delimiters. Use Ctrl+S (or Cmd+S) to save from the detail page.

## Database changes and tests

Apply future schema migrations with:

```bash
flask --app run.py db upgrade
```

Run the test suite:

```bash
pytest
```

The optional History browser test uses a temporary SQLite database, the Python `playwright` package and a local `chromium` executable. Run it with `BROWSER_TESTS=1 pytest -q tests/test_history_browser.py`. Set `BROWSER_OUTPUT` to a directory to keep the screenshots.

SQLite is used for simple local operation. SQLAlchemy relationships and foreign-key constraints keep the model portable and make adding other engineering subjects require no code changes.

## Raspberry Pi deployment

The Makefile uses SSH and rsync. Set `PI_HOST` and `PI_DIR` in an untracked `Makefile.local` or pass them on the command line. Use a dedicated directory because rsync deletes remote project files that are absent locally.

```bash
make pi-deploy PI_HOST=web@raspberrypi.local PI_DIR=/home/web/apps/hibbeler
```

Deployment copies any local database and uploads without overwriting existing remote copies. It then installs dependencies, applies migrations, and starts Gunicorn on port 5000. Use `make pi-restart`, `make pi-status`, `make pi-stop`, or `make pi-logs` with the same settings.

## Learning path

Open **Statistics** to see your level, total XP and the distance to the next threshold. Explore the graph, pin a level and review credited exercises or level history. **Exercise counts** retains the original count chart. The [learning path guide](AI/LEARNING_PATH.md) covers navigation and scoring.

**My collection** in Statistics has two tabs. The same practice earns 1,000 creatures and 1,000 characters. Zombie is available from the start as a prologue. The [character collection guide](AI/INTELLECTUAL_UNIVERSE.md) explains search, the 72 available portraits, the missing artwork and offline verification. See the [collection guide](AI/COLLECTION.md) for screenshots, attribution, migration, recovery and offline verification.
