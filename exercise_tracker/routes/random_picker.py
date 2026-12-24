from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import db
from sqlalchemy.orm import selectinload

from ..models import Book, Chapter, Exercise, RandomExerciseDraw, Subject
from ..services.random_exercise_service import (
    SOLVED_FILTERS,
    draw_random_exercises,
    get_pool_counts,
    reset_random_history,
    validate_scope,
)


bp = Blueprint("random_picker", __name__, url_prefix="/random")


def _optional_int(value):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid selection identifier.") from exc


def _int_list(values, name):
    raw_values = values.getlist(name) if hasattr(values, "getlist") else [values.get(name)]
    result = []
    for value in raw_values:
        if value in (None, ""):
            continue
        try:
            parsed = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid chapter selection.") from exc
        if parsed not in result:
            result.append(parsed)
    return result


def _selection(values, choose_default=False):
    subjects = Subject.query.order_by(Subject.name).all()
    subject_id = _optional_int(values.get("subject_id"))
    if subject_id is None and choose_default and subjects:
        default_subject = (
            Subject.query.join(Book).join(Chapter).join(Exercise)
            .order_by(Subject.name)
            .first()
        )
        subject_id = (default_subject or subjects[0]).id
    book_id = _optional_int(values.get("book_id"))
    chapter_ids = _int_list(values, "chapter_id")
    solved_filter = values.get("solved_filter", "unsolved")
    if solved_filter not in SOLVED_FILTERS:
        raise ValueError("Choose a valid exercise-state filter.")
    try:
        count = int(values.get("count", 1))
    except (TypeError, ValueError) as exc:
        raise ValueError("Number of exercises must be an integer.") from exc
    if not 1 <= count <= 100:
        raise ValueError("Number of exercises must be between 1 and 100.")
    if subject_id is not None:
        validate_scope(subject_id, book_id, chapter_ids)
    return subjects, subject_id, book_id, chapter_ids, solved_filter, count


def _picker_url(subject_id, book_id, chapter_ids, solved_filter, count, **extra):
    values = {
        "subject_id": subject_id,
        "book_id": book_id or "",
        "chapter_id": chapter_ids or "",
        "solved_filter": solved_filter,
        "count": count,
        **extra,
    }
    return url_for("random_picker.index", **values)


@bp.get("")
def index():
    try:
        subjects, subject_id, book_id, chapter_ids, solved_filter, count = _selection(
            request.args, choose_default=True,
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("random_picker.index"))
    books = Book.query.filter_by(subject_id=subject_id).order_by(Book.sort_order, Book.title).all() if subject_id else []
    chapters = Chapter.query.filter_by(book_id=book_id).order_by(Chapter.sort_order, Chapter.id).all() if book_id else []
    counts = get_pool_counts(subject_id, book_id, chapter_ids, solved_filter) if subject_id else None
    reset_count = get_pool_counts(subject_id, book_id, chapter_ids, "all")["drawn"] if subject_id else 0
    batch_id = request.args.get("batch_id", "").strip()
    results = []
    if batch_id:
        results = (
            RandomExerciseDraw.query.filter_by(batch_id=batch_id)
            .options(
                selectinload(RandomExerciseDraw.exercise)
                .selectinload(Exercise.chapter)
                .selectinload(Chapter.book)
            )
            .order_by(RandomExerciseDraw.id)
            .all()
        )
    return render_template(
        "random_picker/index.html", subjects=subjects, books=books, chapters=chapters,
        subject_id=subject_id, book_id=book_id, chapter_ids=chapter_ids,
        solved_filter=solved_filter, count=count, counts=counts, results=results,
        reset_count=reset_count,
    )


@bp.post("/generate")
def generate():
    try:
        _subjects, subject_id, book_id, chapter_ids, solved_filter, count = _selection(request.form)
        if subject_id is None:
            raise ValueError("Choose a subject.")
        selected, batch_id, available_before = draw_random_exercises(
            count, subject_id, book_id, chapter_ids, solved_filter,
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("random_picker.index"))
    if not selected:
        pool = get_pool_counts(subject_id, book_id, chapter_ids, solved_filter)
        if pool["scope_total"] == 0 and book_id:
            flash("This book does not contain imported exercise identifiers yet.", "error")
        elif pool["total"] == 0:
            flash("No exercises match the selected solved-state filter.", "error")
        else:
            flash("All eligible exercises in this selection have already been generated.", "error")
    elif count > available_before:
        flash(
            f"Only {available_before} unused eligible exercises remained, so {len(selected)} were generated.",
            "success",
        )
    else:
        flash(f"Generated {len(selected)} random exercise{'s' if len(selected) != 1 else ''}.", "success")
    return redirect(_picker_url(
        subject_id, book_id, chapter_ids, solved_filter, count,
        batch_id=batch_id if selected else "",
    ))


@bp.post("/reset")
def reset():
    try:
        _subjects, subject_id, book_id, chapter_ids, solved_filter, count = _selection(request.form)
        if subject_id is None:
            raise ValueError("Choose a subject.")
        deleted = reset_random_history(subject_id, book_id, chapter_ids)
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("random_picker.index"))
    if deleted:
        flash(f"Random history reset for {deleted} exercise{'s' if deleted != 1 else ''}. These exercises can now be generated again.", "success")
    else:
        flash("No random history existed in this selection.", "success")
    return redirect(_picker_url(subject_id, book_id, chapter_ids, solved_filter, count))


@bp.get("/history")
def history():
    draws = (
        RandomExerciseDraw.query
        .options(
            selectinload(RandomExerciseDraw.exercise)
            .selectinload(Exercise.chapter)
            .selectinload(Chapter.book)
        )
        .order_by(RandomExerciseDraw.drawn_at.desc(), RandomExerciseDraw.id.desc())
        .all()
    )
    return render_template("random_picker/history.html", draws=draws)


@bp.post("/history/<int:draw_id>/delete")
def delete_history_entry(draw_id):
    draw = db.get_or_404(RandomExerciseDraw, draw_id)
    identifier = draw.exercise.identifier
    db.session.delete(draw)
    db.session.commit()
    flash(
        f"Exercise {identifier} was removed from random history and can be generated again.",
        "success",
    )
    return redirect(url_for("random_picker.history"))
