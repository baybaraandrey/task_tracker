from flask import Blueprint, render_template
from sqlalchemy.orm import selectinload

from ..models import Book, Chapter, Exercise


bp = Blueprint("history", __name__, url_prefix="/history")


@bp.get("")
def index():
    exercises = (
        Exercise.query
        .filter(Exercise.solved.is_(True))
        .options(selectinload(Exercise.chapter).selectinload(Chapter.book).selectinload(Book.subject))
        .order_by(Exercise.solved_at.desc(), Exercise.updated_at.desc(), Exercise.id.desc())
        .all()
    )
    return render_template("history/index.html", exercises=exercises)
