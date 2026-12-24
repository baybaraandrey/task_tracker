from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import json
import re
from threading import Barrier

import pytest
from flask_migrate import upgrade, downgrade

from exercise_tracker import create_app, db
from exercise_tracker.levels import schema
from exercise_tracker.levels.metadata import digest, inputs, suggest, validate
from exercise_tracker.levels.planning import benchmark_error, benchmark_template, catalog, sample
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
    plan = targets(280, earned, [15]*5)
    assert (plan[8]["count"], plan[9]["count"]) == (2, 5)
    assert level(355) == 10 and targets(280, earned, [10]*8)[9]["count"] == 8
    assert targets(280, earned, [10, 14])[8]["short"] == 1


def test_credit_lifecycle_and_audit(client):
    c = library()
    assert client.post("/statistics/weights/1", data={"xp": "15", "reason": "Method selection"}).status_code == 302
    assert client.post("/statistics/override/1", data={"xp": "20", "reason": "Model"}).status_code == 302
    assert post(client, 1).status_code == 302
    post(client, 1)
    assert chart(client)["xp"] == 20
    client.post("/statistics/override/1", data={"xp": ""})
    post(client, 1, False)
    assert chart(client)["xp"] == 0
    assert chart(client)["records"][0][-1] == 20
    post(client, 1)
    assert chart(client)["xp"] == 20
    assert [r.kind for r in db.session.execute(schema.events.select())] == ["solve", "reverse", "restore"]
    url = "/statistics/revalue"

    def token():
        return re.search('name="token" value="([^"]+)"', client.get(url).text)[1]

    old = token()
    assert client.post(url, data={"token": old}).status_code == 400
    assert client.post(url, data={"token": old, "confirm": "yes"}).status_code == 302
    assert chart(client)["xp"] == 15
    assert client.post(url, data={"token": old, "confirm": "yes"}).status_code == 400
    client.post(url, data={"token": token(), "undo": "1"})
    assert chart(client)["xp"] == 20 and db.session.get(Exercise, 1).solution_text == "preserve"
    schema.verify(db.session.connection())
    db.session.delete(c)
    db.session.commit()
    assert chart(client)["xp"] == 0


def test_routes_and_pinned_goal(client):
    c = library()
    empty = Book(title=c.book.title, subject=c.book.subject)
    db.session.add(empty)
    db.session.commit()
    post(client, 1)
    assert client.post("/statistics/plan", data={"scope": f"book:{empty.id}", "pace": 3}).status_code == 302
    result = chart(client)
    assert result["possible"] == 1 and result["levels"][1]["short"] == 15
    assert result["xp"] == 10 and len(result["records"]) == 1
    client.post("/statistics/plan", data={"scope": "mixed", "subjects": ["subject:1"], "pace": 3})
    assert chart(client)["levels"][1]["count"] == 2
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
    assert "No exercises left here" in client.get("/statistics").text


def test_suggestion_review_and_invalid_input(client):
    library()
    item = catalog()[1]
    payload = inputs(item)
    suggestion = suggest(json.dumps(payload))
    assert client.get("/statistics/weights").status_code == 200
    assert client.get("/statistics/weights/export").json["chapters"] == [payload]
    preview = client.post("/statistics/weights/review", data={"id": "1"})
    assert "Accept selected" in preview.text and not catalog()[1]["xp"]
    for invalid in ({"weight_tenths": 31}, {"weight_tenths": 1.1}, {"skills": ["fake"]},
                    {"chapter_id": 9}, {"check": "<script>"}, {"reason": "a"*301}):
        with pytest.raises(ValueError):
            validate([dict(suggestion, **invalid)], catalog())
    with pytest.raises(ValueError):
        validate([suggestion, suggestion], catalog())
    data = {"accept": "1", "model": "local-v1", "item-1": json.dumps(suggestion), "hash-1": digest(payload)}
    assert client.post("/statistics/weights/apply", data=data).status_code == 302
    assert catalog()[1]["locked"]
    assert client.post("/statistics/weights/apply", data=data).status_code == 400
    assert not client.get("/statistics/weights/export").json["chapters"]


def test_benchmark_and_activity_windows(client):
    today = date(2026, 12, 21)
    template = benchmark_template("all", today, "UTC")
    data = dict(template, cohort="Calculus learners", source="Class summary", sample_size=20, mean=3)
    assert benchmark_error(data, template) is None
    for bad in ({"sample_size": 19}, {"includes_inactive_weeks": False}, {"excludes_self": False},
                {"mean": float("nan")}, {"scope": "book:1"}, {"end": "2024-01-01"}):
        assert benchmark_error(dict(data, **bad), template)
    assert sample([], today)["rates"] is None
    counts = sample([today-timedelta(days=i) for i in (1, 15, 22, 29)], today)
    assert counts["weeks"] == [1, 0, 1, 1, 1, 0, 0, 0]
    assert counts["rates"] and counts["recent"] == .75 and counts["prior"] == .25
    assert "Peer average unavailable" in client.get("/statistics").text
    assert client.post("/statistics/benchmark", data={"data": "[]"}).status_code == 400
    data.update(benchmark_template("all", date.today(), "UTC"))
    data.update(cohort="Study group", source="Group totals", sample_size=20, mean=3)
    assert client.post("/statistics/benchmark", data={"data": json.dumps(data)}).status_code == 302
    assert "Peer mean 3" in client.get("/statistics").text
    client.post("/statistics/benchmark", data={"clear": ""})
    assert "Peer average unavailable" in client.get("/statistics").text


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


def test_provider_is_explicit_cached_and_fails_closed(app, client):
    library()
    calls = []

    def provider(request, timeout):
        calls.append(request)
        return [request["example"]]

    app.config.update(EFFORT_PROVIDER=provider, EFFORT_MODEL="fixture")
    client.get("/statistics")
    assert not calls
    for _ in range(2):
        assert client.post("/statistics/weights/review", data={"provider": "yes"}).status_code == 200
    assert len(calls) == 1
    assert set(calls[0]["chapters"][0]) == {"chapter_id", "subject", "book", "edition", "number", "title"}

    def unavailable(request, timeout):
        raise TimeoutError("Private service error")
    app.config["EFFORT_PROVIDER"] = unavailable
    response = client.post("/statistics/weights/review", data={"provider": "yes"})
    assert response.status_code == 400 and "Private service" not in response.text
    assert not catalog()[1]["xp"]


def test_real_progression_and_stable_route(client):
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
    client.post("/statistics/plan", data={"scope": "chapter:1", "pace": 2})
    plan = chart(client)
    assert plan["xp"] == 280 and plan["levels"][8]["count"] == 2
    assert plan["levels"][9]["count"] == 5
    for key in [27, 28]:
        post(client, key)
    assert chart(client)["current"] == 9
    for key in [29, 30, 31]:
        post(client, key)
    assert chart(client)["xp"] == 355 and chart(client)["current"] == 10


def test_route_topics_and_plan_do_not_cross_scopes(client):
    c = library()
    other = Subject(name="Engineering", slug="engineering")
    b = Book(title=c.book.title, subject=other)
    ch = Chapter(book=b, number="9", title="Torsion")
    db.session.add(Exercise(chapter=ch, identifier="9.5-0"))
    db.session.commit()
    client.post("/statistics/plan", data={"scope": f"book:{b.id}", "pace": 5})
    data = chart(client)
    assert len(data["records"]) == 1
    assert "shaft" in next(iter(data["topics"].values()))["application"]
    assert data["levels"][1]["short"] == 15
    db.session.delete(b)
    db.session.commit()
    assert chart(client)["records"] == []


def test_history_keeps_calendar_gaps_and_timezone(app, client):
    app.config["TIMEZONE"] = "Europe/Oslo"
    c = library(2)
    for exercise, day in zip(c.exercises, (1, 8)):
        exercise.solved = True
        exercise.solved_at = datetime(2026, 1, day, 23, 59)
    db.session.commit()
    points = chart(client)["timeline"]["points"]
    assert [(p[0], p[2]) for p in points] == [("2026-01-02", 10), ("2026-01-09", 20)]
