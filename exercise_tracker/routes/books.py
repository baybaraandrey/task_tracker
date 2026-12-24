from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from .. import db
from ..models import Book, Subject
from ..services.image_service import remove_image


bp = Blueprint("books", __name__, url_prefix="/books")


def populate_book(book):
    book.title = request.form.get("title", "").strip()
    book.short_title = request.form.get("short_title", "").strip() or None
    book.author = request.form.get("author", "").strip() or None
    book.edition = request.form.get("edition", "").strip() or None
    book.units = request.form.get("units", "").strip() or None
    book.description = request.form.get("description", "").strip() or None
    book.sort_order = request.form.get("sort_order", 0, type=int) or 0
    book.subject_id = request.form.get("subject_id", type=int)


@bp.get("")
def index():
    return render_template("books/index.html", books=Book.query.order_by(Book.sort_order, Book.title).all())


@bp.route("/new", methods=["GET", "POST"])
def create():
    subjects = Subject.query.order_by(Subject.name).all()
    book = Book()
    if request.method == "POST":
        populate_book(book)
        if not book.title:
            flash("Book title is required.", "error")
        elif not db.session.get(Subject, book.subject_id):
            flash("Choose a valid subject.", "error")
        else:
            db.session.add(book)
            db.session.commit()
            flash("Book created. Add its first chapter below.", "success")
            return redirect(url_for("books.detail", book_id=book.id))
    return render_template("books/form.html", book=None, draft=book, subjects=subjects)


@bp.route("/<int:book_id>/edit", methods=["GET", "POST"])
def edit(book_id):
    book = db.get_or_404(Book, book_id)
    subjects = Subject.query.order_by(Subject.name).all()
    if request.method == "POST":
        populate_book(book)
        if not book.title:
            flash("Book title is required.", "error")
        elif not db.session.get(Subject, book.subject_id):
            flash("Choose a valid subject.", "error")
        else:
            db.session.commit()
            flash("Book updated.", "success")
            return redirect(url_for("books.detail", book_id=book.id))
    return render_template("books/form.html", book=book, draft=book, subjects=subjects)


@bp.get("/<int:book_id>")
def detail(book_id):
    book = db.get_or_404(Book, book_id)
    query = request.args.get("q", "").strip().lower()
    status = request.args.get("status", "all")
    visible = {}
    for chapter in book.chapters:
        exercises = chapter.exercises
        if query:
            exercises = [item for item in exercises if query in item.identifier.lower()]
        if status == "solved":
            exercises = [item for item in exercises if item.solved]
        elif status == "unsolved":
            exercises = [item for item in exercises if not item.solved]
        visible[chapter.id] = exercises
    return render_template("books/detail.html", book=book, visible=visible, query=query, status=status)


@bp.get("/<int:book_id>/delete")
def confirm_delete(book_id):
    return render_template("books/delete.html", book=db.get_or_404(Book, book_id))


@bp.post("/<int:book_id>/delete")
def delete(book_id):
    book = db.get_or_404(Book, book_id)
    filenames = [image.filename for chapter in book.chapters for exercise in chapter.exercises for image in exercise.images]
    db.session.delete(book)
    db.session.commit()
    for filename in filenames:
        remove_image(filename, current_app.config["UPLOAD_FOLDER"])
    flash("Book and its chapters and exercises were deleted.", "success")
    return redirect(url_for("books.index"))
