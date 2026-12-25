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


def history_rows(response):
    import re
    assert response.status_code == 200
    return [int(i) for i in re.findall(r'class="history-summary" data-id="(\d+)"', response.text)]


def make_paged_history():
    from datetime import timedelta
    records = []
    for name, title in (("zoology", "atlas"), ("Analysis", "Volume"), ("Physics", "atlas")):
        book = Book(title="Full " + title, short_title=title, subject=Subject(name=name, slug=name.lower()))
        for number in ("10", "2"):
            chapter = Chapter(number=number, book=book)
            for i in range(10):
                records.append(Exercise(
                    chapter=chapter, identifier=f"{number}-{i}", solved=True,
                    solved_at=datetime(2025, 11, 1) + timedelta(minutes=i // 2),
                ))
    db.session.add_all(records)
    db.session.commit()
    return records


def test_history_all_sorts_stable_across_pages(client):
    records = make_paged_history()
    expected = sorted(records, key=lambda r: (r.solved_at, r.id), reverse=True)
    assert history_rows(client.get("/history")) == [r.id for r in expected[:25]]
    for column, key in [
        ("solved", lambda r: (r.solved_at, r.id)),
        ("subject", lambda r: r.chapter.book.subject.name.casefold()),
        ("book", lambda r: r.chapter.book.display_title.casefold()),
        ("chapter", lambda r: int(r.chapter.number)),
    ]:
        for direction in ("asc", "desc"):
            ids = []
            for page in range(1, 4):
                response = client.get(f"/history?sort={column}&direction={direction}&page={page}")
                assert f'aria-sort="{direction}ending"' in response.text
                assert f"Page {page} of 3" in response.text
                chunk = history_rows(response)
                assert len(chunk) == (10 if page == 3 else 25)
                ids.extend(chunk)
            assert ids == [r.id for r in sorted(expected, key=key, reverse=direction == "desc")]


def test_history_filters_full_scope_sort_and_bounds(client):
    records = make_paged_history()
    first, other = records[0].chapter, records[-1].chapter
    query = f"subject_id={first.book.subject_id}&book_id={first.book_id}&chapter_id={first.id}"
    response = client.get("/history?" + query + "&page=8&sort=book&direction=asc")
    assert set(history_rows(response)) == {r.id for r in records if r.chapter_id == first.id}
    assert "10 matching" in response.text and "60 solved exercises" in response.text
    assert "Page 1 of 1" in response.text and 'rel="next"' not in response.text
    assert 'sort=book&amp;direction=desc&amp;page=1' in response.text
    assert "Volume" not in response.text
    assert len(history_rows(client.get(f"/history?chapter_id={other.id}"))) == 10
    assert len(history_rows(client.get(f"/history?book_id={first.book_id}"))) == 20
    mismatch = client.get(f"/history?subject_id={first.book.subject_id}&book_id={other.book_id}&chapter_id={other.id}")
    assert set(history_rows(mismatch)) == {r.id for r in records if r.chapter.book_id == first.book_id}
    stale = client.get("/history?chapter_id=999999")
    assert "No matching exercises" in stale.text and "Clear filters" in stale.text
    assert "Page 3 of 3" in client.get("/history?page=99999").text
    for args in ("page=0", "page=-2", "page=bad", "sort=id&direction=bogus", "subject_id=!!",
                 "chapter_id=9999999999999999999999999999999"):
        assert history_rows(client.get("/history?" + args)) == history_rows(client.get("/history"))


def test_history_special_chapters_and_undated_solves(client):
    old, new, _ = make_history_library()
    book = new.chapter.book
    special = [Exercise(chapter=Chapter(number=name, sort_order=index, book=book),
                        identifier="review", solved=True) for index, name in enumerate(("Z", "Appendix A"))]
    db.session.add_all(special)
    db.session.commit()
    assert history_rows(client.get("/history?sort=chapter&direction=asc")) == [
        new.id, old.id, special[0].id, special[1].id]
    response = client.get("/history?direction=asc")
    assert history_rows(response)[:2] == [old.id, new.id]
    assert response.text.count("Undated") == 2


def test_history_reviews_are_lazy_scoped_escaped_and_read_only(client):
    from sqlalchemy import event
    from exercise_tracker.models import ExerciseImage

    first, empty, unsolved = make_history_library()
    twin = Exercise(chapter=Chapter(number="1", book=Book(title="Duplicate", subject=first.chapter.book.subject)),
                    identifier=first.identifier, solution_text="Other book", solved=True)
    first.solution_text = "<script>bad()</script> **Comment** $x^2$"
    first.images = [ExerciseImage(filename=f"{n}.png", original_filename=f"{n}<caption>.png", sort_order=pos)
                    for n, pos in [(1, 4), (2, 2), (3, 2)]]
    db.session.add(twin)
    db.session.commit()
    before = list(db.session.connection().connection.driver_connection.iterdump())
    queries = []
    def capture(_conn, _cursor, statement, *_args):
        queries.append(statement.lower())
    event.listen(db.engine, "before_cursor_execute", capture)
    try:
        page = client.get("/history")
    finally:
        event.remove(db.engine, "before_cursor_execute", capture)
    assert len(queries) == 2 and not any("solution_text" in q or "exercise_image" in q for q in queries)
    assert "bad()" not in page.text and "Other book" not in page.text
    assert page.text.count('aria-expanded="false"') == 3
    assert 'colspan="6"' in page.text and f'aria-controls="review-{first.id}"' in page.text
    details = client.get(f"/history/{first.id}/review")
    assert details.status_code == 200 and details.cache_control.no_store
    assert details.text.index("2.png") < details.text.index("3.png") < details.text.index("1.png")
    assert "&lt;caption&gt;" in details.text and "&lt;script&gt;" in details.text
    assert "<script>" not in details.text and "Other book" not in details.text
    assert "Other book" in client.get(f"/history/{twin.id}/review").text
    assert "No images or notes" in client.get(f"/history/{empty.id}/review").text
    assert client.get(f"/history/{unsolved.id}/review").status_code == 404
    assert client.get("/history/999999/review").status_code == 404
    assert client.post(f"/history/{first.id}/review").status_code == 405
    assert before == list(db.session.connection().connection.driver_connection.iterdump())
