from datetime import datetime, timezone

from exercise_tracker import db
from exercise_tracker.models import Book, Chapter, Exercise, Subject


def make_history_library():
    subject = Subject(name="Mechanics", slug="mechanics")
    book = Book(subject=subject, title="Test Book")
    chapter = Chapter(book=book, number="1", title="Testing")
    older = Exercise(
        chapter=chapter, identifier="1-1", solved=True,
        solved_at=datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc),
    )
    newer = Exercise(
        chapter=chapter, identifier="1-2", solved=True,
        solved_at=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc),
    )
    unsolved = Exercise(chapter=chapter, identifier="1-3")
    db.session.add(subject)
    db.session.commit()
    return older, newer, unsolved


def test_history_lists_only_solved_exercises_newest_first(app, client):
    older, newer, unsolved = make_history_library()
    response = client.get("/history")
    assert response.status_code == 200
    assert response.data.index(newer.identifier.encode()) < response.data.index(older.identifier.encode())
    assert unsolved.identifier.encode() not in response.data
    assert b"2026-02-01 10:00" in response.data


def test_solved_timestamp_tracks_state_transition(app, client):
    _older, _newer, exercise = make_history_library()
    response = client.post(
        f"/exercises/{exercise.id}",
        data={"solved": "on", "solution_text": "Solved now", "sort_order": "0"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    db.session.refresh(exercise)
    first_solved_at = exercise.solved_at
    assert first_solved_at is not None

    client.post(
        f"/exercises/{exercise.id}",
        data={"solved": "on", "solution_text": "Edited later", "sort_order": "0"},
    )
    db.session.refresh(exercise)
    assert exercise.solved_at == first_solved_at

    client.post(
        f"/exercises/{exercise.id}",
        data={"solution_text": "Back to work", "sort_order": "0"},
    )
    db.session.refresh(exercise)
    assert exercise.solved is False
    assert exercise.solved_at is None
    assert exercise.identifier.encode() not in client.get("/history").data


def test_history_navigation_tab_is_visible(app, client):
    response = client.get("/")
    assert response.status_code == 200
    assert b'href="/history"' in response.data
    assert b">History</a>" in response.data
