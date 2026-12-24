import random
from uuid import uuid4

from sqlalchemy.orm import selectinload

from .. import db
from ..models import Book, Chapter, Exercise, RandomExerciseDraw, Subject


SOLVED_FILTERS = {"unsolved", "solved", "all"}


def normalize_chapter_ids(chapter_ids=None):
    if chapter_ids in (None, ""):
        return []
    if isinstance(chapter_ids, (str, int)):
        chapter_ids = [chapter_ids]
    normalized = []
    for chapter_id in chapter_ids:
        if chapter_id in (None, ""):
            continue
        try:
            chapter_id = int(chapter_id)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid chapter selection.") from exc
        if chapter_id not in normalized:
            normalized.append(chapter_id)
    return normalized


def validate_scope(subject_id, book_id=None, chapter_ids=None):
    chapter_ids = normalize_chapter_ids(chapter_ids)
    subject = db.session.get(Subject, subject_id)
    if not subject:
        raise ValueError("Choose a valid subject.")
    book = None
    chapters = []
    if book_id is not None:
        book = db.session.get(Book, book_id)
        if not book or book.subject_id != subject.id:
            raise ValueError("The selected book does not belong to this subject.")
    if chapter_ids:
        if book is None:
            raise ValueError("Choose a book before choosing chapters.")
        chapters = Chapter.query.filter(Chapter.id.in_(chapter_ids)).all()
        if len(chapters) != len(chapter_ids) or any(chapter.book_id != book.id for chapter in chapters):
            raise ValueError("One or more selected chapters do not belong to this book.")
    return subject, book, chapters


def _scope_query(subject_id, book_id=None, chapter_ids=None, solved_filter="all"):
    if solved_filter not in SOLVED_FILTERS:
        raise ValueError("Choose a valid exercise-state filter.")
    chapter_ids = normalize_chapter_ids(chapter_ids)
    validate_scope(subject_id, book_id, chapter_ids)
    query = Exercise.query.join(Chapter).join(Book).filter(Book.subject_id == subject_id)
    if book_id is not None:
        query = query.filter(Book.id == book_id)
    if chapter_ids:
        query = query.filter(Chapter.id.in_(chapter_ids))
    if solved_filter == "unsolved":
        query = query.filter(Exercise.solved.is_(False))
    elif solved_filter == "solved":
        query = query.filter(Exercise.solved.is_(True))
    return query


def get_eligible_exercises(
    subject_id, book_id=None, chapter_ids=None, solved_filter="unsolved",
):
    return (
        _scope_query(subject_id, book_id, chapter_ids, solved_filter)
        .filter(~Exercise.random_draw.has())
        .options(selectinload(Exercise.chapter).selectinload(Chapter.book))
        .all()
    )


def get_pool_counts(subject_id, book_id=None, chapter_ids=None, solved_filter="unsolved"):
    matching = _scope_query(subject_id, book_id, chapter_ids, solved_filter).count()
    remaining = (
        _scope_query(subject_id, book_id, chapter_ids, solved_filter)
        .filter(~Exercise.random_draw.has())
        .count()
    )
    scope_total = _scope_query(subject_id, book_id, chapter_ids, "all").count()
    return {"total": matching, "drawn": matching - remaining, "remaining": remaining, "scope_total": scope_total}


def draw_random_exercises(
    count, subject_id, book_id=None, chapter_ids=None, solved_filter="unsolved",
):
    if not isinstance(count, int) or not 1 <= count <= 100:
        raise ValueError("Number of exercises must be between 1 and 100.")
    chapter_ids = normalize_chapter_ids(chapter_ids)
    eligible = get_eligible_exercises(subject_id, book_id, chapter_ids, solved_filter)
    selected = random.sample(eligible, min(count, len(eligible)))
    batch_id = str(uuid4())
    if len(chapter_ids) == 1:
        scope_type, scope_id = "chapter", chapter_ids[0]
    elif chapter_ids:
        scope_type, scope_id = "chapters", None
    elif book_id is not None:
        scope_type, scope_id = "book", book_id
    else:
        scope_type, scope_id = "subject", subject_id
    for exercise in selected:
        db.session.add(RandomExerciseDraw(
            exercise=exercise,
            batch_id=batch_id,
            source_scope_type=scope_type,
            source_scope_id=scope_id,
        ))
    db.session.commit()
    return selected, batch_id, len(eligible)


def reset_random_history(subject_id, book_id=None, chapter_ids=None):
    exercise_ids = [
        exercise_id for (exercise_id,) in
        _scope_query(subject_id, book_id, chapter_ids, "all")
        .with_entities(Exercise.id)
        .all()
    ]
    if not exercise_ids:
        return 0
    deleted = (
        RandomExerciseDraw.query
        .filter(RandomExerciseDraw.exercise_id.in_(exercise_ids))
        .delete(synchronize_session=False)
    )
    db.session.commit()
    return deleted
