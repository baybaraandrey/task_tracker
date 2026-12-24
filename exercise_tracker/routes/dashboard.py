from flask import Blueprint, render_template

from ..models import Book, Exercise, Subject


bp = Blueprint("dashboard", __name__)


@bp.get("/")
def index():
    subjects = Subject.query.order_by(Subject.name).all()
    books = Book.query.order_by(Book.sort_order, Book.title).all()
    total = Exercise.query.count()
    solved = Exercise.query.filter_by(solved=True).count()
    return render_template(
        "dashboard.html", subjects=subjects, books=books, total=total, solved=solved,
        percentage=(solved / total * 100) if total else 0,
    )
