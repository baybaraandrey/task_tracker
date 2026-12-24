from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from .. import db
from ..models import Book, Chapter
from ..services.image_service import remove_image


bp = Blueprint("chapters", __name__, url_prefix="/chapters")


@bp.route("/book/<int:book_id>/new", methods=["GET", "POST"])
def create(book_id):
    book = db.get_or_404(Book, book_id)
    if request.method == "POST":
        number = request.form.get("number", "").strip()
        if not number:
            flash("Chapter number is required.", "error")
        else:
            chapter = Chapter(
                book=book, number=number, title=request.form.get("title", "").strip() or None,
                sort_order=request.form.get("sort_order", 0, type=int) or 0,
            )
            db.session.add(chapter)
            try:
                db.session.commit()
                flash("Chapter created.", "success")
                return redirect(url_for("books.detail", book_id=book.id, _anchor=f"chapter-{chapter.id}"))
            except IntegrityError:
                db.session.rollback()
                flash("That chapter number already exists in this book.", "error")
    return render_template("chapters/form.html", book=book, chapter=None)


@bp.route("/<int:chapter_id>/edit", methods=["GET", "POST"])
def edit(chapter_id):
    chapter = db.get_or_404(Chapter, chapter_id)
    if request.method == "POST":
        number = request.form.get("number", "").strip()
        if not number:
            flash("Chapter number is required.", "error")
        else:
            chapter.number = number
            chapter.title = request.form.get("title", "").strip() or None
            chapter.sort_order = request.form.get("sort_order", 0, type=int) or 0
            try:
                db.session.commit()
                flash("Chapter updated.", "success")
                return redirect(url_for("books.detail", book_id=chapter.book_id, _anchor=f"chapter-{chapter.id}"))
            except IntegrityError:
                db.session.rollback()
                flash("That chapter number already exists in this book.", "error")
    return render_template("chapters/form.html", book=chapter.book, chapter=chapter)


@bp.post("/<int:chapter_id>/delete")
def delete(chapter_id):
    chapter = db.get_or_404(Chapter, chapter_id)
    book_id = chapter.book_id
    filenames = [image.filename for exercise in chapter.exercises for image in exercise.images]
    db.session.delete(chapter)
    db.session.commit()
    for filename in filenames:
        remove_image(filename, current_app.config["UPLOAD_FOLDER"])
    flash("Chapter and its exercises were deleted.", "success")
    return redirect(url_for("books.detail", book_id=book_id))
