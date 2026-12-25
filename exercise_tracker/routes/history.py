import re
from collections import Counter

from flask import Blueprint, render_template, request, url_for
from sqlalchemy import case, func
from sqlalchemy.orm import joinedload, load_only, raiseload

from .. import db
from ..models import Book, Chapter, Exercise, Subject


bp = Blueprint("history", __name__, url_prefix="/history")
PAGE_SIZE = 25
SORTS = ("solved", "subject", "book", "chapter")


def positive_int(key):
    value = request.args.get(key, type=int)
    return value if value and 0 < value < 2**63 else None


def chapter_order(row):
    number = row.number.strip().casefold()
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", number):
        return (0, tuple(map(int, number.split("."))))
    # Keep named sections and appendices in the order assigned in the book.
    return (1, row.sort_order, number)


@bp.get("")
def index():
    # Fetch only one row per solved chapter for all filter choices and counts.
    # Column projections avoid loading solution text and the model's select-in relationships.
    title = func.coalesce(func.nullif(Book.short_title, ""), Book.title).label("book")
    solved = (db.select(Subject.id.label("subject_id"), Subject.name.label("subject"),
                        Book.id.label("book_id"), title, Chapter.id.label("chapter_id"),
                        Chapter.number, Chapter.title, Chapter.sort_order)
              .select_from(Exercise).join(Chapter).join(Book).join(Subject)
              .where(Exercise.solved.is_(True)))
    scope = db.session.execute(solved.add_columns(func.count().label("solves"))
                               .group_by(Chapter.id)).all()
    total = sum(row.solves for row in scope)
    subjects = {row.subject_id: row.subject for row in scope}
    subject = positive_int("subject_id")
    book = positive_int("book_id")
    chapter = positive_int("chapter_id")
    subject_rows = [row for row in scope if not subject or row.subject_id == subject]
    books = {row.book_id: row for row in subject_rows}
    if subject and book not in books:
        book = None
    chapters = [row for row in subject_rows if not book or row.book_id == book]
    if (subject or book) and not any(row.chapter_id == chapter for row in chapters):
        chapter = None
    matches = [row for row in chapters if not chapter or row.chapter_id == chapter]
    count = sum(row.solves for row in matches)
    pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(positive_int("page") or 1, pages)
    sort = request.args.get("sort", "solved")
    if sort not in SORTS:
        sort = "solved"
    direction = "asc" if request.args.get("direction") == "asc" else "desc"

    order = []
    if matches and sort != "solved":
        # Equal titles/numbers share a rank. Use Unicode case folding, then let
        # SQLite order by the rank and break ties across the entire result set.
        key = {"subject": lambda row: row.subject.casefold(),
               "book": lambda row: row.book.casefold(), "chapter": chapter_order}[sort]
        ranks = {value: i for i, value in enumerate(sorted({key(row) for row in matches}))}
        rank = case({row.chapter_id: ranks[key(row)] for row in matches}, value=Chapter.id)
        order.append(rank.asc() if direction == "asc" else rank.desc())
    if sort == "solved" and direction == "asc":
        order.extend([Exercise.solved_at.asc().nulls_last(), Exercise.id.asc()])
    else:
        order.extend([Exercise.solved_at.desc().nulls_last(), Exercise.id.desc()])
    query = (solved.add_columns(Exercise.id, Exercise.identifier, Exercise.solved_at)
             .where(Chapter.id.in_([row.chapter_id for row in matches]))
             .order_by(*order).offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE))
    exercises = db.session.execute(query).all()

    filters = dict(subject_id=subject, book_id=book, chapter_id=chapter)

    def history_url(target_page=1, column=None):
        next_direction = direction
        if column:
            next_direction = "desc" if column == sort and direction == "asc" else "asc"
        return url_for("history.index", **filters, sort=column or sort,
                       direction=next_direction, page=target_page)

    def book_order(row):
        return row.book.casefold(), row.subject.casefold(), row.book_id

    duplicates = Counter((row.subject_id, row.book.casefold()) for row in books.values())

    def book_label(row):
        label = row.book if subject else f"{row.book} · {row.subject}"
        if duplicates[row.subject_id, row.book.casefold()] > 1:
            label += f" #{row.book_id}"
        return label

    return render_template(
        "history/index.html", exercises=exercises, total=total, count=count, page=page, pages=pages,
        filters=filters, filtered=any(filters.values()), sort=sort, direction=direction,
        history_url=history_url, subjects=sorted(subjects.items(), key=lambda item: item[1].casefold()),
        books=sorted(books.values(), key=book_order), book_label=book_label,
        chapters=sorted(chapters, key=lambda row: (book_order(row), chapter_order(row), row.chapter_id)),
    )


@bp.get("/<int:exercise_id>/review")
def review(exercise_id):
    if exercise_id >= 2**63:
        return "", 404
    query = (db.select(Exercise)
             .where(Exercise.id == exercise_id, Exercise.solved.is_(True))
             .options(load_only(Exercise.identifier, Exercise.solution_text),
                      joinedload(Exercise.images), raiseload("*")))
    exercise = db.session.execute(query).unique().scalar_one_or_none()
    if exercise is None:
        return "", 404
    return render_template("history/review.html", exercise=exercise), {"Cache-Control": "no-store"}
