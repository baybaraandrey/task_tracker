from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import db
from ..models import Subject
from .helpers import commit_or_flash, unique_slug


bp = Blueprint("subjects", __name__, url_prefix="/subjects")


@bp.get("")
def index():
    return render_template("subjects/index.html", subjects=Subject.query.order_by(Subject.name).all())


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Subject name is required.", "error")
        else:
            subject = Subject(name=name, slug=unique_slug(name), description=request.form.get("description", "").strip())
            db.session.add(subject)
            if commit_or_flash("A subject with that name already exists."):
                flash("Subject created.", "success")
                return redirect(url_for("subjects.index"))
    return render_template("subjects/form.html", subject=None)


@bp.route("/<int:subject_id>/edit", methods=["GET", "POST"])
def edit(subject_id):
    subject = db.get_or_404(Subject, subject_id)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Subject name is required.", "error")
        else:
            subject.name = name
            subject.slug = unique_slug(name, subject.id)
            subject.description = request.form.get("description", "").strip()
            if commit_or_flash("A subject with that name already exists."):
                flash("Subject updated.", "success")
                return redirect(url_for("subjects.index"))
    return render_template("subjects/form.html", subject=subject)


@bp.post("/<int:subject_id>/delete")
def delete(subject_id):
    subject = db.get_or_404(Subject, subject_id)
    if subject.books:
        flash("Move or delete this subject's books before deleting it.", "error")
    else:
        db.session.delete(subject)
        db.session.commit()
        flash("Subject deleted.", "success")
    return redirect(url_for("subjects.index"))
