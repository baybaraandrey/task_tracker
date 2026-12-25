"""The second catalog is a projection of the existing practice history."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import pytest

from exercise_tracker import db
from exercise_tracker.levels import collection, discovery, minds, schema
from exercise_tracker.levels.scoring import THRESHOLDS
from exercise_tracker.models import Exercise
from tools.minds import images
from test_levels import chart, file_app, library, post, stewart


def test_character_release():
    rows = minds.catalog()
    minds.validate(rows)
    placement = [(r["level"], r["id"], r["name"], r["rarity"]) for r in rows]
    assert hashlib.sha256(json.dumps(placement).encode()).hexdigest() == (
        "64620723135e59de84d4a85eb164d207e4c7bcbef30f4db2d450b9db627096ac")
    fixed = json.loads(Path(__file__).with_name("mind_milestones.json").read_text())
    assert {str(r["level"]): [r["name"], r["source"]] for r in rows if r["milestone"]} == {
        n: row[:2] for n, row in fixed.items()
    }
    assert Counter(r["category"] for r in rows) == dict(zip(minds.CATEGORIES, [650, 200, 100, 50, 1]))
    assert rows[420]["scores"] == [87, 85, 82, 94, 92, 72]
    assert "616" in rows[725]["continuity"] and "1610" in rows[890]["continuity"]
    for change in (dict(scores=[False]*6), dict(aliases=["Tony Stark"]), dict(level=1),
                   dict(id=rows[1]["id"]), dict(profile=""), dict(rarity="Rarely")):
        with pytest.raises(ValueError):
            minds.validate([dict(rows[0], **change), *rows[1:]])
    with pytest.raises(ValueError):
        minds.card(-1)


def test_cleared_artwork_and_gap_list():
    art = minds.art()
    report = images.audit(art)
    assert report == json.loads(images.REVIEW.read_text())
    assert not report["near"]
    assert images.decoded(images.ART / art["1000"]["portrait"], 384)[0] != images.decoded(
        images.ART.parent / "creatures" / collection.creature(1000)["portrait"], 384)[0]
    gaps = (images.ROOT / "AI/MISSING_PORTRAITS.md").read_text()
    assert [int(l.split("|")[1]) for l in gaps.splitlines() if l.startswith("| ") and
            l.split("|")[1].strip().isdigit()] == [n for n in range(1001) if str(n) not in art]
    with pytest.raises(ValueError):
        images.check(1, dict(art["1"], thumb="../1-96.webp"))


def test_prologue_and_continue(client):
    library()
    page = client.get("/statistics").text
    for text in ("Jellyfish", "White Rabbit", "Characters · 2 / 1,001", "Creatures · 1 / 1,000",
                 "3 exercises to level 2", 'id="continue" href="/exercises/1"'):
        assert text in page
    compact = client.get("/statistics/characters").json
    assert len(compact) == 1001 and "challenge" not in compact[420]
    assert compact[0]["name"] == "Zombie" and compact[1000]["name"] == "The Ultimate Mind"
    assert "companion" not in client.get("/statistics/characters/0").json
    assert client.get("/statistics/characters/1001").status_code == 404
    assert client.get("/statistics/characters/420").json["companion"] == collection.creature(420)["name"]
    assert discovery.highest() == 1
    db.session.execute(schema.overrides.insert().values(exercise_id=1, xp=30, reason="saved"))
    db.session.commit()
    assert "1 exercise to level 2" in client.get("/statistics").text
    post(client, 1)
    update = client.get("/exercises/1").text
    assert "Bill the Lizard" in update and "Zombie" not in update
    assert chart(client)["xp"] == 30


def jump():
    library(1)
    def add(start, end):
        db.session.execute(Exercise.__table__.insert(), [
            dict(identifier=f"p{i}", chapter_id=1, solved=True) for i in range(start, end)])
        db.session.commit()
    before = (THRESHOLDS[417]+9)//10
    add(0, before)
    first = discovery.highest()
    add(before, (THRESHOLDS[420]+9)//10)
    last = discovery.highest()
    assert (first, last) == (418, 421)
    return first, last


def test_jump_and_one_shot_summary(client):
    first, last = jump()
    assert db.session.scalars(db.select(discovery.history.c.level).where(
        discovery.history.c.level > first).order_by(discovery.history.c.level)).all() == [419,420,421]
    with client.session_transaction() as session:
        session["collection_award"] = [first+1, last, None]
    page = client.get("/statistics").text
    assert page.count('id="award"') == 1 and "3 new pairs" in page
    assert "Donatello" in page and "discoveries=419" in page and "through=421" in page
    assert 'id="award"' not in client.get("/statistics").text
    discovery.verify(db.session.connection())


def test_preexisting_reversal_installations_and_reset(tmp_path):
    for i in range(2):
        directory = tmp_path / str(i)
        directory.mkdir()
        app = file_app(directory)
        client = app.test_client()
        with app.app_context():
            db.create_all()
            assert discovery.highest() == 1
            if i == 0:
                stewart()
                assert chart(client)["xp"] == 290
                post(client, 30)
                assert chart(client)["xp"] == 300
                post(client, 31)
                assert chart(client)["xp"] == 310
                post(client, 31, False)
                discovery.install(db.session.connection())
                page = app.test_client().get("/statistics").text
                assert "Characters · 10 / 1,001" in page and 'id="award"' not in page
                assert chart(client)["current"] == 8 and discovery.highest() == 9
                db.session.remove()
                db.drop_all()
                db.create_all()
                assert discovery.highest() == 1
            assert "Characters · 2 / 1,001" in client.get("/statistics").text
