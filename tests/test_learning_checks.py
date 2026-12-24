from datetime import datetime, timedelta

import pytest
from flask_migrate import downgrade, upgrade

from exercise_tracker import db
from exercise_tracker.levels import lessons, research
from exercise_tracker.levels.metadata import teaching
from exercise_tracker.models import Book, Chapter, Exercise, Subject
from test_levels import chart, file_app


def stewart():
    book = Book(title="Calculus Early Transcendentals", author="James Stewart", edition="7",
                subject=Subject(name="Mathematics", slug="math"))
    chapter = Chapter(book=book, number="2", title="Limits and Derivatives")
    for i, name in enumerate([f"2.6-{k}" for k in range(27)] + ["2.7-54", "2.7-53", "2.7-1", "2.7-2", "2.7-3"]):
        chapter.exercises.append(Exercise(identifier=name, solved=i < 29, sort_order=i,
                                          solved_at=datetime(2025, 1, 1)+timedelta(hours=i) if i < 29 else None))
    db.session.add(book)
    db.session.commit()


def test_transition_and_surplus(client):
    stewart()
    data = chart(client)
    assert data["xp"] == 290 and data["current"] == 8
    assert data["position"] == pytest.approx(8 + 30/45)
    goal = data["levels"][8]
    assert goal["gap"] == 15 and goal["count"] == 2
    assert [r[1] for r in data["records"][goal["first"]:data["earned"]]] == ["2.6-26", "2.7-54", "2.7-53"]
    assert [r[1] for r in data["records"][data["earned"]:goal["stop"]]] == ["2.7-1", "2.7-2"]
    assert 'href="/exercises/30">Continue with 2.7-1 · +10 XP' in client.get("/statistics").text
    first = client.post("/exercises/30", data={"solved":"on"}, follow_redirects=True)
    assert "300 XP" in first.text and "5 XP to level 9" in first.text and "1 exercise left" in first.text
    assert "Continue with 2.7-2" in first.text
    second = client.post("/exercises/31", data={"solved":"on"}, follow_redirects=True)
    assert "Exercise 2.7-2 added 10 XP and took you to level 9" in second.text
    assert "310 XP" in second.text and "41 XP to level 10" in second.text
    assert "5 / 46 XP" in client.get("/statistics").text
    client.post("/exercises/31", data={})
    assert "took you" not in client.post("/exercises/31", data={"solved":"on"}, follow_redirects=True).text
    assert chart(client)["xp"] == 310


def test_interest_review_and_mapping(client):
    stewart()
    url = "/statistics/lesson/1:2.7"
    def topic():
        return chart(client)["topics"]["1:2.7"]
    assert topic()["lesson"]["benchmark"] == "MA33214"
    assert "encoder" in topic()["lesson"]["challenge"]
    client.post("/statistics/interest", data={"interest": "marine"})
    assert "tide" in topic()["lesson"]["challenge"]
    assert client.get(url).status_code == 200
    form = dict(topic()["lesson"], fingerprint=topic()["fingerprint"], interest="marine", title="Check the tide")
    assert client.post(url, data=form).status_code == 400
    form["reviewed"] = "yes"
    for bad in ({"title": "Top 1 percentile"}, {"benchmark": "unknown"}, {"worked": "<script>"}):
        assert client.post(url, data={**form, **bad}).status_code == 400
    assert client.post(url, data=form).status_code == 302
    assert topic()["lesson"]["title"] == "Check the tide"
    assert client.post(url, data={**form, "reset":""}).status_code == 302
    assert topic()["lesson"]["title"] != "Check the tide"
    db.session.get(Book, 1).edition = "8"
    db.session.commit()
    assert "reasoning" not in topic()["lesson"]
    assert chart(client)["xp"] == 290


def test_math_attempts_and_population_comparison(client):
    stewart()
    assert research.results()["count"] == 0
    url = "/statistics/assessment"
    for mode in ("review", "assisted", "first"):
        assert client.post(url, data=dict(item="MA33214", mode=mode, score=1)).status_code == 302
    assert research.results()["count"] == 1
    assert client.post(url, data=dict(item="MA23206", mode="first", score=0)).status_code == 302
    result = research.results()
    assert result["count"] == 2 and result["correct"] == 1
    assert (result["norway"], result["international"]) == (.81, .86)
    assert client.post(url, data=dict(item="MA23206", mode="first", score=1)).status_code == 400
    assert client.post(url, data=dict(item="unknown", mode="first", score=1)).status_code == 400
    assert chart(client)["xp"] == 290


def test_adult_result_and_correction(client):
    url = "/statistics/assessment"
    def send(score, **kw):
        return client.post(url, data={"item":research.PEW,"score":score,"mode":"first", **kw})
    html = client.get("/statistics").text
    assert "4,464 U.S. adults" in html and "6.7/11" in html and "median 7/11" in html
    for bad in ("-1", "12", "3.5", "", "NaN"):
        assert send(bad).status_code == 400
    assert send(0).status_code == 302
    row = research.results()["first"]
    assert row.day and row.score == 0 and row.assessment == research.PEW
    assert send(9,id=row.id).status_code == 302
    assert send(11, mode="retry").status_code == 302
    html = client.get("/statistics").text
    assert "2.3 questions above the U.S. adult mean" in html
    assert send(0, id=row.id, delete="").status_code == 302
    assert not research.results()["first"] and len(research.results()["adult"]) == 1
    assert chart(client)["xp"] == 0


def test_single_learner_database_isolation_and_migration(tmp_path):
    for number in (1, 2):
        folder = tmp_path / str(number)
        folder.mkdir()
        app = file_app(folder)
        with app.app_context():
            upgrade(revision="72f97edbb9c1")
            stewart()
            db.session.remove()
            upgrade()
            assert not research.results()["adult"]
            if number == 1:
                research.record(dict(item=research.PEW, score="9", mode="first"))
                db.session.commit()
            db.session.remove()
            assert chart(app.test_client())["xp"] == 290
            db.session.remove()
            downgrade(revision="72f97edbb9c1")
            assert db.session.query(Exercise).filter_by(solved=True).count() == 29


@pytest.mark.parametrize("name,part,expected", [
    ("Integrals", "5.4", "30 L"), ("Differential Equations", "9.5", "1.84 V"),
    ("Equilibrium", "", "450"), ("Torsion", "", "0.751"),
    ("Limits at infinity", "2.6", "3/2"), ("Derivative graphs", "2.8", "−1 V/s"),
    ("Unknown", "", "8 m"),
])
def test_local_checks(name, part, expected):
    chapter = dict(title=name, number=part.partition(".")[0], book="Calculus", edition="7",
                   author="James Stewart", details={})
    card = lessons.build(chapter, part, teaching(chapter, part), set(), "math")
    assert expected in card["worked"]
    assert card["benchmark"] in ("", *research.ITEMS)

def test_undated_pair_no_unrelated_mapping_and_full_path(client):
    stewart()
    db.session.get(Exercise, 28).solved_at = None
    db.session.get(Exercise, 29).solved = False
    db.session.commit()
    assert "reasoning" not in chart(client)["topics"]["1:2.7"]["lesson"]
    db.session.execute(Exercise.__table__.insert(), [
        dict(chapter_id=1, identifier=f"2.8-{i}", solved=True, solved_at=None)
        for i in range(10000)])
    db.session.commit()
    data = chart(client)
    assert data["current"] == data["target"] == 1000
    assert len(data["levels"]) == 1000 and data["xp"] > 99900
    assert data["levels"][-1]["gap"] == 0


def test_public_sources_and_no_network(client):
    page = client.get("/statistics").text
    assert "Your pace" in page and "Peer average unavailable" in page
    assert "Compare with adults" in page
    assert "TIMSS Advanced 2015" in page and "including omissions" in page
    assert "U.S. adults" in page and "2019" in page
    for key, correct, reference, question, result in [
        ("MA23206", 73, 64, 156, 157), ("MA33007", 37, 54, 164, 165), ("MA33214", 8, 22, 166, 166)
    ]:
        block = page.split(f'data-question="{key}"')[1].split("</section>")[0]
        assert f"{correct}%" in block and f"{reference}%" in block
        for index in [question, result]:
            assert f'{research.REPORT["url"]}#page={index}' in block
        assert 'rel="noopener noreferrer"' in block
    assert 'src="https:' not in page
