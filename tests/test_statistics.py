from datetime import date, datetime, time, timedelta, timezone

from exercise_tracker import db
from exercise_tracker.models import Book, Chapter, Exercise, Subject
from exercise_tracker.routes.statistics import activity_level, calculate_streaks


def solved_datetime(day):
    return datetime.combine(day, time(12, 0), tzinfo=timezone.utc)


def make_statistics_library():
    today = date.today()
    subject = Subject(name="Mechanics", slug="mechanics")
    book = Book(subject=subject, title="Test Book")
    chapter = Chapter(book=book, number="1", title="Testing")
    exercises = [
        Exercise(chapter=chapter, identifier="1-1", solved=True, solved_at=solved_datetime(today)),
        Exercise(chapter=chapter, identifier="1-2", solved=True, solved_at=solved_datetime(today)),
        Exercise(
            chapter=chapter, identifier="1-3", solved=True,
            solved_at=solved_datetime(today - timedelta(days=1)),
        ),
        Exercise(
            chapter=chapter, identifier="1-4", solved=True,
            solved_at=solved_datetime(today - timedelta(days=2)),
        ),
        Exercise(chapter=chapter, identifier="1-5"),
    ]
    db.session.add(subject)
    db.session.commit()
    return today, subject, book, exercises


def test_statistics_page_renders_progress_and_daily_heatmap(app, client):
    today, _subject, _book, _exercises = make_statistics_library()

    response = client.get("/statistics")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Statistics" in html
    assert "4 / 5" in html
    assert "80.0% complete" in html
    assert f'data-date="{today.isoformat()}" data-count="2"' in html
    assert html.count('role="gridcell"') == 53 * 7
    assert "Current streak" in html and "Longest streak" in html
    assert "Mechanics" in html and "Test Book" in html


def test_statistics_page_handles_an_empty_library(app, client):
    response = client.get("/statistics")
    assert response.status_code == 200
    assert b"0 / 0" in response.data
    assert b"No progress yet" in response.data


def test_statistics_navigation_tab_is_visible(app, client):
    response = client.get("/")
    assert b'href="/statistics"' in response.data
    assert b">Statistics</a>" in response.data


def test_streak_calculation_allows_a_streak_ending_yesterday():
    today = date(2026, 9, 19)
    dates = {
        today - timedelta(days=1),
        today - timedelta(days=2),
        today - timedelta(days=3),
        today - timedelta(days=8),
    }
    assert calculate_streaks(dates, today) == (3, 3)


def test_activity_levels_group_daily_counts():
    assert [activity_level(count) for count in (0, 1, 2, 4, 7)] == [0, 1, 2, 3, 4]


def test_curve_recalculates_after_adding_a_book_and_changing_solved_state(app, client):
    import json

    def latest():
        html = client.get("/statistics").get_data(as_text=True)
        payload = html.split('id="curve-data">')[1].split("</script>")[0]
        point = json.loads(payload)[-1]
        return point["solved"], point["total"]

    _, subject, _, _ = make_statistics_library()
    assert latest() == (4, 5)
    book = Book(subject=subject, title="New book")
    chapter = Chapter(book=book, number="1")
    exercise = Exercise(chapter=chapter, identifier="1-1")
    db.session.add(book)
    db.session.commit()
    assert latest() == (4, 6)
    client.post(f"/exercises/{exercise.id}", data={"solved": "on"})
    assert latest() == (5, 6)
    client.post(f"/exercises/{exercise.id}", data={})
    assert latest() == (4, 6)


def test_curve_uses_daily_library_size_and_local_dates():
    from zoneinfo import ZoneInfo
    from exercise_tracker.routes.statistics import build_learning_curve

    rows = [
        (datetime(2026, 1, 1), True, datetime(2026, 1, 1, 23, 30)),
        (datetime(2026, 1, 4), False, None),
    ]
    curve, _ = build_learning_curve(rows, date(2026, 1, 4), ZoneInfo("Europe/Oslo"))
    assert [(day["total"], day["solved"]) for day in curve] == [
        (1, 0), (1, 1), (1, 1), (2, 1),
    ]
