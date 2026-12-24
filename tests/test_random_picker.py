from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy.exc import IntegrityError
from werkzeug.datastructures import MultiDict

from exercise_tracker import db
from exercise_tracker.models import Book, Chapter, Exercise, RandomExerciseDraw, Subject
from exercise_tracker.services.random_exercise_service import (
    draw_random_exercises,
    get_eligible_exercises,
    reset_random_history,
)


def make_pool():
    mechanics = Subject(name="Engineering Mechanics", slug="engineering-mechanics")
    statics = Book(subject=mechanics, title="Statics")
    chapter_1 = Chapter(book=statics, number="1", title="Principles")
    chapter_2 = Chapter(book=statics, number="2", title="Vectors")
    exercises = [
        Exercise(chapter=chapter_2, identifier="2-1", solved=True),
        Exercise(chapter=chapter_2, identifier="2-2"),
        Exercise(chapter=chapter_2, identifier="2-3"),
        Exercise(chapter=chapter_2, identifier="2-4"),
        Exercise(chapter=chapter_1, identifier="1-1"),
    ]
    dynamics = Book(subject=mechanics, title="Dynamics")
    chapter_12 = Chapter(book=dynamics, number="12", title="Kinematics")
    dynamics_exercise = Exercise(chapter=chapter_12, identifier="12-1")
    mathematics = Subject(name="Mathematics", slug="mathematics")
    calculus = Book(subject=mathematics, title="Calculus")
    calculus_chapter = Chapter(book=calculus, number="A", title="Limits")
    math_exercise = Exercise(chapter=calculus_chapter, identifier="A-1")
    db.session.add_all([mechanics, mathematics])
    db.session.commit()
    return {
        "mechanics": mechanics, "statics": statics, "chapter_1": chapter_1,
        "chapter_2": chapter_2, "exercises": exercises, "dynamics": dynamics,
        "chapter_12": chapter_12, "dynamics_exercise": dynamics_exercise,
        "mathematics": mathematics, "calculus": calculus, "math_exercise": math_exercise,
    }


def test_requested_count_returned_when_enough_exist(app):
    pool = make_pool()
    selected, _batch, _available = draw_random_exercises(3, pool["mechanics"].id, solved_filter="all")
    assert len(selected) == 3
    assert len({exercise.id for exercise in selected}) == 3


def test_first_draw_does_not_appear_in_second(app):
    pool = make_pool()
    first, _batch, _available = draw_random_exercises(2, pool["mechanics"].id, solved_filter="all")
    second, _batch, _available = draw_random_exercises(2, pool["mechanics"].id, solved_filter="all")
    assert {exercise.id for exercise in first}.isdisjoint(exercise.id for exercise in second)


def test_non_repeat_persists_in_database(app):
    pool = make_pool()
    selected, _batch, _available = draw_random_exercises(1, pool["mechanics"].id, solved_filter="all")
    selected_id = selected[0].id
    subject_id = pool["mechanics"].id
    db.session.remove()
    assert RandomExerciseDraw.query.filter_by(exercise_id=selected_id).one()
    eligible_ids = {exercise.id for exercise in get_eligible_exercises(subject_id, solved_filter="all")}
    assert selected_id not in eligible_ids


def test_requesting_more_than_remaining_returns_remaining(app):
    pool = make_pool()
    selected, _batch, available = draw_random_exercises(
        100, pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, "unsolved",
    )
    assert available == 3
    assert len(selected) == 3


def test_reset_makes_exercises_eligible_again(app):
    pool = make_pool()
    selected, _batch, _available = draw_random_exercises(
        2, pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, "all",
    )
    selected_ids = {exercise.id for exercise in selected}
    assert reset_random_history(pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id) == 2
    eligible_ids = {
        exercise.id for exercise in get_eligible_exercises(
            pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, "all",
        )
    }
    assert selected_ids <= eligible_ids


def test_reset_does_not_modify_solved_status(app):
    pool = make_pool()
    solved = pool["exercises"][0]
    draw_random_exercises(1, pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, "solved")
    reset_random_history(pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id)
    db.session.refresh(solved)
    assert solved.solved is True


def test_subject_filtering(app):
    pool = make_pool()
    eligible = get_eligible_exercises(pool["mathematics"].id, solved_filter="all")
    assert {exercise.id for exercise in eligible} == {pool["math_exercise"].id}


def test_book_filtering(app):
    pool = make_pool()
    eligible = get_eligible_exercises(
        pool["mechanics"].id, book_id=pool["dynamics"].id, solved_filter="all",
    )
    assert {exercise.id for exercise in eligible} == {pool["dynamics_exercise"].id}


def test_chapter_filtering(app):
    pool = make_pool()
    eligible = get_eligible_exercises(
        pool["mechanics"].id, pool["statics"].id, pool["chapter_1"].id, "all",
    )
    assert {exercise.identifier for exercise in eligible} == {"1-1"}


def test_multiple_chapter_filtering_uses_the_union(app):
    pool = make_pool()
    eligible = get_eligible_exercises(
        pool["mechanics"].id,
        pool["statics"].id,
        [pool["chapter_1"].id, pool["chapter_2"].id],
        "all",
    )
    assert {exercise.identifier for exercise in eligible} == {
        "1-1", "2-1", "2-2", "2-3", "2-4",
    }


def test_multiple_chapter_draw_records_a_multi_chapter_scope(app):
    pool = make_pool()
    selected, batch_id, _available = draw_random_exercises(
        1,
        pool["mechanics"].id,
        pool["statics"].id,
        [pool["chapter_1"].id, pool["chapter_2"].id],
        "all",
    )
    draw = RandomExerciseDraw.query.filter_by(batch_id=batch_id).one()
    assert selected
    assert draw.source_scope_type == "chapters"
    assert draw.source_scope_id is None


def test_multiple_chapter_reset_only_resets_selected_chapters(app):
    pool = make_pool()
    chapter_ids = [pool["chapter_1"].id, pool["chapter_2"].id]
    selected, _batch, _available = draw_random_exercises(
        100, pool["mechanics"].id, pool["statics"].id, chapter_ids, "all",
    )
    dynamics_selected, _batch, _available = draw_random_exercises(
        1,
        pool["mechanics"].id,
        pool["dynamics"].id,
        pool["chapter_12"].id,
        "all",
    )

    assert reset_random_history(
        pool["mechanics"].id, pool["statics"].id, chapter_ids,
    ) == len(selected)
    assert RandomExerciseDraw.query.filter_by(
        exercise_id=dynamics_selected[0].id,
    ).one()


@pytest.mark.parametrize(
    ("solved_filter", "expected"),
    [("unsolved", {"2-2", "2-3", "2-4"}), ("solved", {"2-1"}),
     ("all", {"2-1", "2-2", "2-3", "2-4"})],
)
def test_solved_state_filters(app, solved_filter, expected):
    pool = make_pool()
    eligible = get_eligible_exercises(
        pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, solved_filter,
    )
    assert {exercise.identifier for exercise in eligible} == expected


def test_subject_draw_cannot_reappear_in_book_scope(app):
    pool = make_pool()
    selected, _batch, _available = draw_random_exercises(1, pool["mechanics"].id, solved_filter="all")
    drawn = selected[0]
    eligible = get_eligible_exercises(
        pool["mechanics"].id, drawn.chapter.book_id, solved_filter="all",
    )
    assert drawn.id not in {exercise.id for exercise in eligible}


def test_empty_pool_is_handled(app):
    empty_subject = Subject(name="Empty", slug="empty")
    db.session.add(empty_subject)
    db.session.commit()
    selected, _batch, available = draw_random_exercises(1, empty_subject.id)
    assert selected == []
    assert available == 0


def test_generation_batch_has_one_common_batch_id(app):
    pool = make_pool()
    selected, batch_id, _available = draw_random_exercises(3, pool["mechanics"].id, solved_filter="all")
    draws = RandomExerciseDraw.query.filter_by(batch_id=batch_id).all()
    assert len(draws) == len(selected) == 3
    assert {draw.batch_id for draw in draws} == {batch_id}


def test_duplicate_draw_for_exercise_is_prevented(app):
    pool = make_pool()
    exercise = pool["exercises"][0]
    db.session.add_all([
        RandomExerciseDraw(exercise_id=exercise.id, batch_id="batch-one"),
        RandomExerciseDraw(exercise_id=exercise.id, batch_id="batch-two"),
    ])
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_picker_routes_render_and_validate_relationships(app, client):
    pool = make_pool()
    response = client.get(f"/random?subject_id={pool['mechanics'].id}")
    assert response.status_code == 200
    assert b"Random Exercise" in response.data
    response = client.post("/random/generate", data={
        "subject_id": pool["mechanics"].id,
        "book_id": pool["calculus"].id,
        "solved_filter": "all",
        "count": 1,
    }, follow_redirects=True)
    assert b"does not belong to this subject" in response.data


def test_picker_accepts_and_preserves_multiple_chapters(app, client):
    pool = make_pool()
    chapter_ids = [pool["chapter_1"].id, pool["chapter_2"].id]
    response = client.post(
        "/random/generate",
        data=MultiDict([
            ("subject_id", str(pool["mechanics"].id)),
            ("book_id", str(pool["statics"].id)),
            ("chapter_id", str(chapter_ids[0])),
            ("chapter_id", str(chapter_ids[1])),
            ("solved_filter", "all"),
            ("count", "2"),
        ]),
    )

    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["Location"]).query)
    assert query["chapter_id"] == [str(chapter_id) for chapter_id in chapter_ids]
    draws = RandomExerciseDraw.query.all()
    assert len(draws) == 2
    assert {draw.exercise.chapter_id for draw in draws} <= set(chapter_ids)

    response = client.get(response.headers["Location"])
    html = response.get_data(as_text=True)
    for chapter_id in chapter_ids:
        assert f'name="chapter_id" value="{chapter_id}"' in html
        assert f'value="{chapter_id}" data-chapter-name=' in html
    assert html.count('data-chapter-name=') == 2
    assert "2 chapters selected" in html


def test_picker_rejects_a_multi_chapter_selection_from_another_book(app, client):
    pool = make_pool()
    response = client.post(
        "/random/generate",
        data=MultiDict([
            ("subject_id", str(pool["mechanics"].id)),
            ("book_id", str(pool["statics"].id)),
            ("chapter_id", str(pool["chapter_1"].id)),
            ("chapter_id", str(pool["chapter_12"].id)),
            ("solved_filter", "all"),
            ("count", "1"),
        ]),
        follow_redirects=True,
    )
    assert b"One or more selected chapters do not belong to this book" in response.data
    assert RandomExerciseDraw.query.count() == 0


def test_remove_single_history_entry_keeps_exercise_and_makes_it_eligible(app, client):
    pool = make_pool()
    solved = pool["exercises"][0]
    solved.solution_text = "Keep this solution"
    db.session.commit()
    selected, _batch, _available = draw_random_exercises(
        1, pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, "solved",
    )
    exercise_id = selected[0].id
    draw = RandomExerciseDraw.query.filter_by(exercise_id=exercise_id).one()

    response = client.post(
        f"/random/history/{draw.id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"removed from random history" in response.data
    assert RandomExerciseDraw.query.filter_by(exercise_id=exercise_id).first() is None
    exercise = db.session.get(Exercise, exercise_id)
    assert exercise is not None
    assert exercise.solved is True
    assert exercise.solution_text == "Keep this solution"
    eligible_ids = {
        item.id for item in get_eligible_exercises(
            pool["mechanics"].id, pool["statics"].id, pool["chapter_2"].id, "solved",
        )
    }
    assert exercise_id in eligible_ids


def test_remove_history_entry_requires_post(app, client):
    pool = make_pool()
    selected, _batch, _available = draw_random_exercises(1, pool["mechanics"].id, solved_filter="all")
    draw = RandomExerciseDraw.query.filter_by(exercise_id=selected[0].id).one()
    assert client.get(f"/random/history/{draw.id}/delete").status_code == 405
    assert db.session.get(RandomExerciseDraw, draw.id) is not None
