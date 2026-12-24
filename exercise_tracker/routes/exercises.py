import re

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_from_directory, session, url_for
from sqlalchemy.exc import IntegrityError

from .. import db
from ..levels import collection, discovery
from ..levels.lessons import milestones
from ..levels.scoring import level
from ..levels.views import current_plan, exercise_weight
from ..models import Chapter, Exercise, ExerciseImage, utcnow
from ..services.image_service import remove_image, save_image, validate_image


bp = Blueprint("exercises", __name__, url_prefix="/exercises")


def parse_identifiers(text):
    return [value.strip() for value in re.split(r"[,\n\r]+", text) if value.strip()]


def adjacent_exercises(exercise):
    book_exercises = [item for chapter in exercise.chapter.book.chapters for item in chapter.exercises]
    index = next(i for i, item in enumerate(book_exercises) if item.id == exercise.id)
    previous = book_exercises[index - 1] if index else None
    following = book_exercises[index + 1] if index + 1 < len(book_exercises) else None
    return previous, following


@bp.route("/chapter/<int:chapter_id>/new", methods=["GET", "POST"])
def create(chapter_id):
    chapter = db.get_or_404(Chapter, chapter_id)
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        if not identifier:
            flash("Exercise identifier is required.", "error")
        else:
            exercise = Exercise(
                chapter=chapter, identifier=identifier,
                sort_order=request.form.get("sort_order", len(chapter.exercises), type=int),
            )
            db.session.add(exercise)
            try:
                db.session.commit()
                flash("Exercise created.", "success")
                return redirect(url_for("exercises.detail", exercise_id=exercise.id))
            except IntegrityError:
                db.session.rollback()
                flash("That exercise identifier already exists in this chapter.", "error")
    return render_template("exercises/create.html", chapter=chapter)


@bp.route("/chapter/<int:chapter_id>/bulk", methods=["GET", "POST"])
def bulk_create(chapter_id):
    chapter = db.get_or_404(Chapter, chapter_id)
    if request.method == "POST":
        identifiers = parse_identifiers(request.form.get("identifiers", ""))
        if not identifiers:
            flash("Enter at least one exercise identifier.", "error")
        else:
            existing = {item.identifier for item in chapter.exercises}
            added = 0
            skipped = []
            for identifier in identifiers:
                if identifier in existing:
                    skipped.append(identifier)
                    continue
                db.session.add(Exercise(chapter=chapter, identifier=identifier, sort_order=len(existing)))
                existing.add(identifier)
                added += 1
            db.session.commit()
            message = f"Added {added} exercise{'s' if added != 1 else ''}."
            if skipped:
                message += f" Skipped {len(skipped)} duplicate{'s' if len(skipped) != 1 else ''}."
            flash(message, "success")
            return redirect(url_for("books.detail", book_id=chapter.book_id, _anchor=f"chapter-{chapter.id}"))
    return render_template("exercises/bulk.html", chapter=chapter)


@bp.route("/<int:exercise_id>", methods=["GET", "POST"])
def detail(exercise_id):
    if request.method == "POST":
        request.files  # Finish receiving uploads before taking the SQLite write lock.
        # Serialize simultaneous saves before reading the previous solved state.
        db.session.execute(db.text("UPDATE practice_settings SET id=1"))
    exercise = db.get_or_404(Exercise, exercise_id)
    if request.method == "POST":
        uploads = [
            upload for field_name in ("images", "image")
            for upload in request.files.getlist(field_name)
            if upload and upload.filename
        ]
        try:
            for upload in uploads:
                validate_image(upload)
        except ValueError as exc:
            exercise.solved = request.form.get("solved") == "on"
            exercise.solution_text = request.form.get("solution_text", "")
            flash(str(exc), "error")
            previous, following = adjacent_exercises(exercise)
            return render_template(
                "exercises/detail.html", exercise=exercise, weight=exercise_weight(exercise_id),
                previous=previous, following=following,
            ), 400

        solved = request.form.get("solved") == "on"
        newly_solved = solved and not exercise.solved
        if newly_solved:
            previous_high = discovery.highest()
            exercise.solved_at = utcnow()
        elif not solved:
            exercise.solved_at = None
        exercise.solved = solved
        exercise.solution_text = request.form.get("solution_text", "")
        exercise.sort_order = request.form.get("sort_order", exercise.sort_order, type=int)
        stored_files = []
        starting_sort_order = len(exercise.images)
        try:
            for offset, upload in enumerate(uploads):
                filename, original = save_image(upload, current_app.config["UPLOAD_FOLDER"])
                stored_files.append(filename)
                db.session.add(ExerciseImage(
                    exercise=exercise, filename=filename, original_filename=original,
                    sort_order=starting_sort_order + offset,
                ))
            reached = None
            if newly_solved:
                db.session.flush()
                award = exercise_weight(exercise_id).awarded
                balance = db.session.scalar(db.text("SELECT sum(xp) FROM practice_credit WHERE active"))
                if level(balance) > previous_high:
                    result = db.session.execute(milestones.insert().prefix_with("OR IGNORE").values(
                        level=level(balance), earned_at=utcnow()))
                    if result.rowcount:
                        reached = level(balance)
            db.session.commit()
        except Exception:
            db.session.rollback()
            for stored_file in stored_files:
                remove_image(stored_file, current_app.config["UPLOAD_FOLDER"])
            raise
        if newly_solved:
            session["recent_practice"] = exercise_id
            if reached:
                collection.celebrate(previous_high, reached, award)
        if uploads:
            flash(
                f"Exercise saved with {len(uploads)} new image{'s' if len(uploads) != 1 else ''}.",
                "success",
            )
        elif not reached:
            flash("Exercise saved.", "success")
        return redirect(url_for("exercises.detail", exercise_id=exercise.id))
    previous, following = adjacent_exercises(exercise)
    return render_template(
        "exercises/detail.html", exercise=exercise, weight=exercise_weight(exercise_id),
        previous=previous, following=following,
        award=collection.announcement(),
        progress=current_plan() if session.pop("recent_practice", None) == exercise_id else None,
    )


@bp.get("/images/<path:filename>")
def image(filename):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@bp.post("/images/<int:image_id>/delete")
def delete_image(image_id):
    image_record = db.get_or_404(ExerciseImage, image_id)
    exercise_id = image_record.exercise_id
    filename = image_record.filename
    db.session.delete(image_record)
    db.session.commit()
    remove_image(filename, current_app.config["UPLOAD_FOLDER"])
    flash("Image deleted.", "success")
    return redirect(url_for("exercises.detail", exercise_id=exercise_id))


@bp.post("/<int:exercise_id>/delete")
def delete(exercise_id):
    exercise = db.get_or_404(Exercise, exercise_id)
    book_id = exercise.chapter.book_id
    filenames = [image.filename for image in exercise.images]
    db.session.delete(exercise)
    db.session.commit()
    for filename in filenames:
        remove_image(filename, current_app.config["UPLOAD_FOLDER"])
    flash("Exercise deleted.", "success")
    return redirect(url_for("books.detail", book_id=book_id))
