from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
from threading import Barrier

import pytest
from flask_migrate import upgrade, downgrade

from exercise_tracker import create_app, db
from exercise_tracker.levels import schema
from exercise_tracker.levels.scoring import THRESHOLDS, level, position, targets
from exercise_tracker.models import Book, Chapter, Exercise, Subject


def library(size=6):
    subject = Subject(name="Math", slug="math")
    book = Book(title="Unknown book", subject=subject)
    chapter = Chapter(book=book, number="9", title="Differential Equations")
    for n in range(size):
        chapter.exercises.append(Exercise(identifier=f"9.5-{n}", sort_order=n))
    db.session.add(subject)
    db.session.commit()
    return chapter


def stewart():
    book = Book(title="Calculus Early Transcendentals", author="James Stewart", edition="7",
                subject=Subject(name="Mathematics", slug="math"))
    chapter = Chapter(book=book, number="2", title="Limits and Derivatives")
    for i, name in enumerate([f"2.6-{k}" for k in range(27)] + ["2.7-54", "2.7-53", "2.7-1", "2.7-2", "2.7-3"]):
        chapter.exercises.append(Exercise(identifier=name, solved=i < 29, sort_order=i,
                                          solved_at=datetime(2025, 1, 1)+timedelta(hours=i) if i < 29 else None))
    db.session.add(book)
    db.session.commit()


def chart(client):
    html = client.get("/statistics").text
    return json.loads(html.split('id="path-data">')[1].split("</script>")[0])


def post(client, key, solved=True):
    data = {"solution_text": "preserve"}
    if solved:
        data["solved"] = "on"
    return client.post(f"/exercises/{key}", data=data)


def test_thresholds():
    assert [THRESHOLDS[i-1] for i in [1, 2, 8, 9, 10, 1000]] == [0, 25, 260, 305, 351, 99900]
    for n, xp in enumerate(THRESHOLDS, 1):
        assert level(xp) == position(xp) == n
        if n > 1:
            assert THRESHOLDS[n-2] < xp
            assert level(xp-1) == n-1
            assert n-1 < position(xp-1) < n
    assert level(500000) == position(500000) == 1000
    earned = [10]*22 + [15]*4
    assert sum(earned) == 280 and level(280) == 8
    assert position(280) == pytest.approx(8+20/45)
    levels = targets(earned)
    assert levels[8] == dict(xp=305, gap=25, first=24, stop=26)
    assert levels[9] == dict(xp=351, gap=71, first=26, stop=26)
    assert level(355) == 10


def test_saved_weights_and_credit_lifecycle(client):
    chapter = library()
    db.session.execute(schema.chapters.insert().values(
        chapter_id=chapter.id, xp=15, reason="Existing", source="manual", details={}, locked=True))
    db.session.execute(schema.overrides.insert().values(exercise_id=1, xp=20, reason="Existing"))
    db.session.commit()
    post(client, 1)
    post(client, 1)
    assert chart(client)["xp"] == 20
    db.session.execute(schema.overrides.delete())
    db.session.commit()
    post(client, 1, False)
    assert chart(client)["xp"] == 0 and not chart(client)["records"]
    post(client, 1)
    assert chart(client)["xp"] == 20
    assert [r.kind for r in db.session.execute(schema.events.select())] == ["solve", "reverse", "restore"]
    post(client, 2)
    assert chart(client)["xp"] == 35
    assert db.session.get(Exercise, 1).solution_text == "preserve"
    schema.verify(db.session.connection())
    db.session.delete(chapter)
    db.session.commit()
    assert chart(client)["xp"] == 0


def test_pinned_goal(client):
    library()
    post(client, 1)
    for form in ({"scope": "all", "pace": "4"}, {"goal": "1001"}, {"goal": "NaN"}):
        assert client.post("/statistics/plan", data=form).status_code == 400
    client.post("/statistics/plan", data={"goal": 1000})
    assert chart(client)["target"] == 1000
    assert chart(client)["xp"] == 10
    client.post("/statistics/plan", data={"goal": ""})
    assert chart(client)["target"] == 2
    client.post("/statistics/plan", data={"goal": 2})
    post(client, 2)
    post(client, 3)
    assert "Goal reached!" in client.get("/statistics").text
    page = client.get("/statistics").text
    assert "Goal reached!" not in page and "Pinned L2" in page
    assert chart(client)["target"] == 3


def test_empty_undated_and_exhausted(client):
    assert chart(client)["records"] == []
    c = library(1)
    c.exercises[0].solved = True
    db.session.commit()
    assert db.session.execute(schema.events.select()).one().kind == "opening"
    assert chart(client)["xp"] == 10
    assert chart(client)["timeline"] == {"opening": 10, "points": []}
    assert "Undated opening credit" in client.get("/statistics").text


def test_saved_profile_and_minimal_payload(client):
    stewart()
    db.session.execute(db.text("UPDATE practice_settings SET scope='removed', pace=99, benchmark='stale'"))
    db.session.execute(schema.preferences.insert().values(learner=1, interest="marine"))
    db.session.commit()
    post(client, 30)
    page = client.get("/statistics").text
    for expected in ("40 / 45 XP", "88.9%", "5 XP to level 9", "Hermit crab", "Mantis shrimp",
                     "Last solve +10 XP", "Level history", "Already counted"):
        assert expected in page
    assert "2.7-2" in page and "2.7-3" not in page
    assert page.count('id="continue" href="/exercises/31"') == 1
    data = chart(client)
    assert data["current"] == 8 and data["xp"] == 300
    assert data["position"] == pytest.approx(8 + 40/45)
    assert set(data) == {"levels", "current", "xp", "position", "target", "records", "labels", "today", "timeline"}
    assert set(data["timeline"]) == {"points", "opening"}
    assert data["levels"][8] == dict(xp=305, gap=5, first=26, stop=30)
    assert len(data["records"]) == 30
    assert db.session.execute(db.text("SELECT scope,pace,benchmark FROM practice_settings")).one() == (
        "removed", 99, "stale")
    assert db.session.scalar(db.select(schema.preferences.c.interest)) == "marine"
    result = client.post("/exercises/31", data={"solved":"on"}, follow_redirects=True)
    assert "Exercise 2.7-2 added 10 XP and took you to level 9" in result.text
    assert "310 XP" in result.text and "41 XP to level 10" in result.text
    assert "5 / 46 XP" in result.text and "Mantis shrimp" in result.text
    for text in ("Continue with", "exercise left", "Route short", "effort", "estimate"):
        assert text not in result.text
    for _ in range(2):
        assert chart(client)["current"] == 9 and chart(client)["xp"] == 310
        assert "Octopus" in client.get("/statistics").text


def test_retired_controls_and_endpoints(client):
    library()
    page = client.get("/statistics").text
    for text in ("Browse questions", "Compare with adults", "Try this", "solves/week", "Week plan",
                 "planned pace", "How this works", "Continue with", "Route reaches", "challenge",
                 "Next exercises", "lesson", "benchmark", "scenario", "What changed", "effort"):
        assert text.lower() not in page.lower()
    for path in ("assessment", "benchmark", "weights", "weights/export", "weights/apply",
                 "weights/review", "weights/1", "override/1", "revalue", "lesson/1:9.5", "interest"):
        for method in (client.get, client.post):
            assert method("/statistics/"+path).status_code == 404


def file_app(tmp_path):
    class Config:
        TESTING = True
        SECRET_KEY = "test"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path}/tracker.db"
        UPLOAD_FOLDER = tmp_path / "uploads"
    return create_app(Config)


def test_migration_twice_and_rollback(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        upgrade(revision="afbb00d48369")
        c = library(2)
        c.exercises[0].solved = c.exercises[1].solved = True
        c.exercises[0].solved_at = datetime(2026, 2, 1)
        c.exercises[0].solution_text = "original"
        db.session.commit()
        db.session.remove()
        upgrade()
        upgrade()
        schema.install(db.session.connection())
        rows = db.session.execute(schema.events.select().order_by(schema.events.c.id)).all()
        assert len(rows) == 2 and rows[1].at is None and rows[0].at.day == 1
        db.session.remove()
        downgrade(revision="afbb00d48369")
        assert db.session.get(Exercise, 1).solution_text == "original"


def test_concurrent_saves(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        db.create_all()
        library(1)
    barrier = Barrier(2)

    def solve(_):
        with app.test_client() as client:
            barrier.wait(timeout=5)
            return post(client, 1).status_code
    with ThreadPoolExecutor(max_workers=2) as workers:
        assert list(workers.map(solve, range(2))) == [302, 302]
    with app.app_context():
        assert len(db.session.execute(schema.events.select()).all()) == 1
        schema.verify(db.session.connection())


def test_real_progression_and_stable_awards(client):
    chapter = library(31)
    for exercise in chapter.exercises[22:]:
        db.session.execute(schema.overrides.insert().values(exercise_id=exercise.id, xp=15, reason="Multistep"))
    for exercise in chapter.exercises[:26]:
        exercise.solved = True
        exercise.solved_at = datetime(2026, 1, 1)
    db.session.commit()
    assert chart(client)["xp"] == 280
    db.session.add(Book(title="Another book", subject=chapter.book.subject))
    db.session.commit()
    assert chart(client)["xp"] == 280 and chart(client)["levels"][8]["gap"] == 25
    for key in [27, 28]:
        post(client, key)
    assert chart(client)["current"] == 9
    for key in [29, 30, 31]:
        post(client, key)
    assert chart(client)["xp"] == 355 and chart(client)["current"] == 10


def test_history_keeps_calendar_gaps_and_timezone(app, client):
    app.config["TIMEZONE"] = "Europe/Oslo"
    c = library(2)
    for exercise, day in zip(c.exercises, (1, 8)):
        exercise.solved = True
        exercise.solved_at = datetime(2026, 1, day, 23, 59)
    db.session.commit()
    points = chart(client)["timeline"]["points"]
    assert [(p[0], p[2]) for p in points] == [("2026-01-02", 10), ("2026-01-09", 20)]
