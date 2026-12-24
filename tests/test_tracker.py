import json
from io import BytesIO

import pytest
from sqlalchemy.exc import IntegrityError

from exercise_tracker import db
from exercise_tracker.models import Book, Chapter, Exercise, ExerciseImage, Subject
from exercise_tracker.services.image_service import allowed_image
from exercise_tracker.services.import_service import (
    import_combined_seed,
    import_exercises,
    import_hibbeler_outline,
)


def make_library():
    subject = Subject(name="Mechanics", slug="mechanics")
    book = Book(subject=subject, title="Test Statics")
    chapter = Chapter(book=book, number="2", title="Vectors")
    exercise = Exercise(chapter=chapter, identifier="2-1")
    db.session.add(subject)
    db.session.commit()
    return subject, book, chapter, exercise


def test_create_full_hierarchy(app):
    subject, book, chapter, exercise = make_library()
    assert subject.books == [book]
    assert chapter.exercises == [exercise]
    assert exercise.identifier == "2-1"


def test_duplicate_exercise_prevention(app):
    _, _, chapter, _ = make_library()
    db.session.add(Exercise(chapter=chapter, identifier="2-1"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_solved_solution_and_progress(app, client):
    subject, book, chapter, exercise = make_library()
    response = client.post(
        f"/exercises/{exercise.id}",
        data={"solved": "on", "solution_text": "First line\nSecond line", "sort_order": "0"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    db.session.refresh(exercise)
    assert exercise.solved is True
    assert exercise.solution_text == "First line\nSecond line"
    assert chapter.solved_exercises == book.solved_exercises == subject.solved_exercises == 1
    assert chapter.total_exercises == book.total_exercises == subject.total_exercises == 1
    assert book.completion_percentage == 100.0
    assert b"Exercise saved" in response.data


def test_bulk_create_skips_duplicates(app, client):
    _, book, chapter, _ = make_library()
    response = client.post(
        f"/exercises/chapter/{chapter.id}/bulk",
        data={"identifiers": "2-1, 2-2\nF2-1"}, follow_redirects=True,
    )
    assert response.status_code == 200
    assert {item.identifier for item in chapter.exercises} == {"2-1", "2-2", "F2-1"}
    assert b"Skipped 1 duplicate" in response.data
    assert book.total_exercises == 3


def test_json_import_is_repeatable(app, tmp_path):
    payload = {
        "subject": "Fluid Mechanics",
        "book": {"title": "Demo Fluid Book", "edition": "1", "units": "SI"},
        "chapters": [{"number": "A", "title": "Demo", "exercises": ["A-1", "A-2"]}],
    }
    source = tmp_path / "book.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    book, created, skipped = import_exercises(source)
    assert book.subject.name == "Fluid Mechanics"
    assert (created, skipped, book.total_exercises) == (2, 0, 2)
    book, created, skipped = import_exercises(source)
    assert (created, skipped, book.total_exercises) == (0, 2, 2)


def test_image_extension_validation():
    assert allowed_image("diagram.PNG")
    assert allowed_image("photo.jpeg")
    assert allowed_image("scan.webp")
    assert not allowed_image("notes.pdf")
    assert not allowed_image("no-extension")


def test_exercise_accepts_multiple_images_in_one_upload(app, client):
    _, _, _, exercise = make_library()
    response = client.post(
        f"/exercises/{exercise.id}",
        data={
            "solution_text": "Images attached",
            "sort_order": "0",
            "images": [
                (BytesIO(b"first image"), "diagram.png"),
                (BytesIO(b"second image"), "calculation.JPG"),
                (BytesIO(b"third image"), "result.webp"),
            ],
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    images = ExerciseImage.query.filter_by(exercise_id=exercise.id).order_by(
        ExerciseImage.sort_order,
    ).all()
    assert [image.original_filename for image in images] == [
        "diagram.png", "calculation.JPG", "result.webp",
    ]
    assert [image.sort_order for image in images] == [0, 1, 2]
    assert all((app.config["UPLOAD_FOLDER"] / image.filename).is_file() for image in images)
    assert b"Exercise saved with 3 new images" in response.data


def test_invalid_file_prevents_entire_multi_image_upload(app, client):
    _, _, _, exercise = make_library()
    response = client.post(
        f"/exercises/{exercise.id}",
        data={
            "solution_text": "Keep draft visible",
            "sort_order": "0",
            "images": [
                (BytesIO(b"valid"), "diagram.png"),
                (BytesIO(b"invalid"), "notes.pdf"),
            ],
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert ExerciseImage.query.filter_by(exercise_id=exercise.id).count() == 0
    assert not list(app.config["UPLOAD_FOLDER"].iterdir())
    assert b"Keep draft visible" in response.data


def test_solution_page_includes_safe_latex_preview(app, client):
    _, _, _, exercise = make_library()
    exercise.solution_text = r"Force: $F=ma$\n$$\sum F_x = 0$$\n<script>alert(1)</script>"
    db.session.commit()

    response = client.get(f"/exercises/{exercise.id}")

    assert response.status_code == 200
    assert b"mathjax@3.2.2" in response.data
    assert b'data-solution-tab="preview"' in response.data
    assert b"$F=ma$" in response.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in response.data
    assert b"<script>alert(1)</script>" not in response.data


def test_hibbeler_outline_import_is_repeatable(app, tmp_path):
    source = tmp_path / "outline.txt"
    source.write_text(
        """BOOK: ENGINEERING MECHANICS — STATICS
15th Edition in SI Units
## CHAPTER 1 — General Principles
1-1
F1-1
R1-1
""",
        encoding="utf-8",
    )
    results = import_hibbeler_outline(source)
    book, created, skipped = results[0]
    assert book.author == "R. C. Hibbeler"
    assert book.edition == "15"
    assert book.units == "SI"
    assert (created, skipped, book.total_exercises) == (3, 0, 3)
    book, created, skipped = import_hibbeler_outline(source)[0]
    assert (created, skipped, book.total_exercises) == (0, 3, 3)


def test_combined_seed_imports_structure_and_is_repeatable(app, tmp_path):
    payload = {
        "schema_version": 1,
        "summary": {"books": 1},
        "books": [{
            "book_id": "sample-book",
            "subject": "Physics",
            "title": "Sample Physics",
            "authors": ["A. Author", "B. Author"],
            "edition": "2nd Edition",
            "units": "SI",
            "extraction_status": "complete",
            "exercise_count": 2,
            "chapters": [{
                "number": "1",
                "title": "Motion",
                "exercise_groups": {"standard": ["1-1"], "review": ["R1-1"]},
                "exercise_count": 2,
            }],
        }],
    }
    source = tmp_path / "combined.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    stats = import_combined_seed(source)
    assert stats["books_created"] == 1
    assert stats["exercises_created"] == 2
    book = Book.query.filter_by(title="Sample Physics").one()
    assert book.author == "A. Author, B. Author"
    assert book.total_exercises == 2
    stats = import_combined_seed(source)
    assert stats["books_created"] == 0
    assert stats["exercises_created"] == 0
    assert stats["exercises_skipped"] == 2


def test_combined_seed_schema_two_does_not_duplicate(app, tmp_path):
    payload = {
        "schema_version": 2,
        "summary": {"books": 1, "total_exercises": 2},
        "books": [{
            "book_id": "sample-v2",
            "subject": "Mathematics",
            "title": "Sample Mathematics",
            "authors": ["A. Author"],
            "edition": "1st Edition",
            "chapters": [{
                "number": "1",
                "title": "Algebra",
                "exercise_count": 2,
                "exercises": [
                    {"identifier": "1.1", "group": "problems"},
                    {"identifier": "R1.1", "group": "review", "source_identifier": "1"},
                ],
            }],
        }],
    }
    source = tmp_path / "combined-v2.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    first = import_combined_seed(source)
    second = import_combined_seed(source)
    assert first["exercises_created"] == 2
    assert second["exercises_created"] == 0
    assert second["exercises_skipped"] == 2
    book = Book.query.filter_by(title="Sample Mathematics").one()
    assert {exercise.identifier for exercise in book.chapters[0].exercises} == {"1.1", "R1.1"}
