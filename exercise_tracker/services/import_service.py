import json
import re
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError

from .. import db
from ..models import Book, Chapter, Exercise, Subject
from ..routes.helpers import unique_slug


def _required_string(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return value.strip()


def import_exercises(path):
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read valid JSON: {exc}") from exc

    subject_name = _required_string(payload.get("subject"), "subject")
    book_data = payload.get("book")
    chapters_data = payload.get("chapters")
    if not isinstance(book_data, dict):
        raise ValueError("book must be an object.")
    if not isinstance(chapters_data, list):
        raise ValueError("chapters must be a list.")
    book_title = _required_string(book_data.get("title"), "book.title")

    subject = Subject.query.filter_by(name=subject_name).first()
    if not subject:
        subject = Subject(name=subject_name, slug=unique_slug(subject_name))
        db.session.add(subject)
        db.session.flush()

    book = Book.query.filter_by(subject_id=subject.id, title=book_title).first()
    if not book:
        book = Book(subject=subject, title=book_title)
        db.session.add(book)
    for field in ("short_title", "author", "edition", "units", "description"):
        if field in book_data:
            setattr(book, field, str(book_data[field]).strip() or None)
    book.sort_order = int(book_data.get("sort_order", book.sort_order or 0))
    db.session.flush()

    created = 0
    skipped = 0
    for chapter_index, chapter_data in enumerate(chapters_data):
        if not isinstance(chapter_data, dict):
            raise ValueError("Each chapter must be an object.")
        number = _required_string(chapter_data.get("number"), "chapter.number")
        exercises = chapter_data.get("exercises", [])
        if not isinstance(exercises, list):
            raise ValueError(f"Exercises for chapter {number} must be a list.")
        chapter = Chapter.query.filter_by(book_id=book.id, number=number).first()
        if not chapter:
            chapter = Chapter(book=book, number=number)
            db.session.add(chapter)
        chapter.title = str(chapter_data.get("title", "")).strip() or None
        chapter.sort_order = int(chapter_data.get("sort_order", chapter_index))
        db.session.flush()
        existing = {item.identifier for item in chapter.exercises}
        for exercise_index, raw_identifier in enumerate(exercises):
            identifier = _required_string(raw_identifier, f"exercise in chapter {number}")
            if identifier in existing:
                skipped += 1
                continue
            db.session.add(Exercise(chapter=chapter, identifier=identifier, sort_order=exercise_index))
            existing.add(identifier)
            created += 1
    try:
        db.session.commit()
    except (IntegrityError, ValueError) as exc:
        db.session.rollback()
        raise ValueError(f"Import failed: {exc}") from exc
    return book, created, skipped


def import_hibbeler_outline(path):
    """Import the chapter outline and identifiers from the supplied text format."""
    source = Path(path)
    try:
        lines = source.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ValueError(f"Could not read identifier file: {exc}") from exc

    parsed_books = []
    current_book = None
    current_chapter = None
    identifier_pattern = re.compile(r"[FR]?\d+-\d+")
    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        book_match = re.fullmatch(r"BOOK: ENGINEERING MECHANICS\s+—\s+(STATICS|DYNAMICS)", line)
        if book_match:
            volume = book_match.group(1).title()
            current_book = {"volume": volume, "chapters": []}
            parsed_books.append(current_book)
            current_chapter = None
            continue
        chapter_match = re.fullmatch(r"## CHAPTER\s+(\S+)\s+—\s+(.+)", line)
        if chapter_match:
            if current_book is None:
                raise ValueError(f"Chapter appears before a book heading on line {line_number}.")
            current_chapter = {
                "number": chapter_match.group(1),
                "title": chapter_match.group(2).strip(),
                "identifiers": [],
            }
            current_book["chapters"].append(current_chapter)
            continue
        if identifier_pattern.fullmatch(line):
            if current_chapter is None:
                raise ValueError(f"Exercise identifier appears before a chapter on line {line_number}.")
            current_chapter["identifiers"].append(line)

    if not parsed_books:
        raise ValueError("No Statics or Dynamics book headings were found.")

    subject = Subject.query.filter_by(name="Engineering Mechanics").first()
    if not subject:
        subject = Subject(name="Engineering Mechanics", slug=unique_slug("Engineering Mechanics"))
        db.session.add(subject)
        db.session.flush()

    results = []
    try:
        for book_index, parsed_book in enumerate(parsed_books):
            title = f"Engineering Mechanics: {parsed_book['volume']}"
            book = Book.query.filter_by(subject_id=subject.id, title=title).first()
            if not book:
                book = Book(subject=subject, title=title)
                db.session.add(book)
            book.short_title = f"Hibbeler {parsed_book['volume']}"
            book.author = "R. C. Hibbeler"
            book.edition = "15"
            book.units = "SI"
            book.sort_order = book_index
            db.session.flush()

            created = 0
            skipped = 0
            for chapter_index, parsed_chapter in enumerate(parsed_book["chapters"]):
                chapter = Chapter.query.filter_by(
                    book_id=book.id, number=parsed_chapter["number"]
                ).first()
                if not chapter:
                    chapter = Chapter(book=book, number=parsed_chapter["number"])
                    db.session.add(chapter)
                chapter.title = parsed_chapter["title"]
                chapter.sort_order = chapter_index
                db.session.flush()
                existing = {exercise.identifier for exercise in chapter.exercises}
                for exercise_index, identifier in enumerate(parsed_chapter["identifiers"]):
                    if identifier in existing:
                        skipped += 1
                        continue
                    db.session.add(Exercise(
                        chapter=chapter,
                        identifier=identifier,
                        sort_order=exercise_index,
                    ))
                    existing.add(identifier)
                    created += 1
            results.append((book, created, skipped))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return results


def _edition_number(value):
    match = re.search(r"\d+", str(value or ""))
    return match.group(0) if match else None


def _find_seed_book(title, edition):
    candidates = Book.query.filter_by(title=title).all()
    edition_number = _edition_number(edition)
    if edition_number:
        matching = [book for book in candidates if _edition_number(book.edition) == edition_number]
        if len(matching) == 1:
            return matching[0]
    return candidates[0] if len(candidates) == 1 else None


def import_combined_seed(path):
    """Upsert all safe metadata and identifiers from a combined seed file."""
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read valid JSON: {exc}") from exc
    schema_version = payload.get("schema_version")
    if schema_version not in {1, 2}:
        raise ValueError("Unsupported or missing schema_version; expected 1 or 2.")
    books_data = payload.get("books")
    if not isinstance(books_data, list):
        raise ValueError("books must be a list.")

    stats = {
        "subjects_created": 0,
        "books_created": 0,
        "chapters_created": 0,
        "exercises_created": 0,
        "exercises_skipped": 0,
    }
    subject_orders = {}
    total_seed_identifiers = 0
    try:
        for book_data in books_data:
            if not isinstance(book_data, dict):
                raise ValueError("Each book must be an object.")
            subject_name = _required_string(book_data.get("subject"), "book.subject")
            title = _required_string(book_data.get("title"), "book.title")
            edition = str(book_data.get("edition", "")).strip() or None
            chapters_data = book_data.get("chapters", [])
            if not isinstance(chapters_data, list):
                raise ValueError(f"chapters for {title} must be a list.")

            subject = Subject.query.filter_by(name=subject_name).first()
            if not subject:
                subject = Subject(name=subject_name, slug=unique_slug(subject_name))
                db.session.add(subject)
                db.session.flush()
                stats["subjects_created"] += 1

            book = _find_seed_book(title, edition)
            if not book:
                book = Book(title=title)
                db.session.add(book)
                stats["books_created"] += 1
            book.subject = subject
            book.author = ", ".join(book_data.get("authors", [])) or None
            book.edition = edition
            book.units = str(book_data.get("units", "")).strip() or None
            book.description = str(book_data.get("exercise_note", "")).strip() or None
            book.sort_order = subject_orders.get(subject_name, 0)
            subject_orders[subject_name] = book.sort_order + 1
            db.session.flush()

            for chapter_order, chapter_data in enumerate(chapters_data):
                if not isinstance(chapter_data, dict):
                    raise ValueError(f"Each chapter for {title} must be an object.")
                number = _required_string(chapter_data.get("number"), f"chapter.number in {title}")
                chapter = Chapter.query.filter_by(book_id=book.id, number=number).first()
                if not chapter:
                    chapter = Chapter(book=book, number=number)
                    db.session.add(chapter)
                    stats["chapters_created"] += 1
                chapter.title = str(chapter_data.get("title", "")).strip() or None
                chapter.sort_order = chapter_order
                db.session.flush()

                identifiers = []
                if schema_version == 1:
                    groups = chapter_data.get("exercise_groups", {})
                    if not isinstance(groups, dict):
                        raise ValueError(f"exercise_groups for {title}, chapter {number} must be an object.")
                    for group_name, group_identifiers in groups.items():
                        if not isinstance(group_identifiers, list):
                            raise ValueError(
                                f"Exercise group {group_name} for {title}, chapter {number} must be a list."
                            )
                        identifiers.extend(
                            _required_string(identifier, f"exercise in {title}, chapter {number}")
                            for identifier in group_identifiers
                        )
                else:
                    exercise_rows = chapter_data.get("exercises", [])
                    if not isinstance(exercise_rows, list):
                        raise ValueError(f"exercises for {title}, chapter {number} must be a list.")
                    for exercise_row in exercise_rows:
                        if not isinstance(exercise_row, dict):
                            raise ValueError(
                                f"Each exercise for {title}, chapter {number} must be an object."
                            )
                        identifiers.append(_required_string(
                            exercise_row.get("identifier"), f"exercise in {title}, chapter {number}",
                        ))
                declared_count = chapter_data.get("exercise_count")
                if declared_count is not None and int(declared_count) != len(identifiers):
                    raise ValueError(
                        f"Exercise count mismatch for {title}, chapter {number}: "
                        f"declared {declared_count}, found {len(identifiers)}."
                    )
                if len(identifiers) != len(set(identifiers)):
                    raise ValueError(f"Duplicate identifier in {title}, chapter {number}.")
                total_seed_identifiers += len(identifiers)

                existing = {exercise.identifier for exercise in chapter.exercises}
                for exercise_order, identifier in enumerate(identifiers):
                    if identifier in existing:
                        stats["exercises_skipped"] += 1
                        continue
                    db.session.add(Exercise(
                        chapter=chapter,
                        identifier=identifier,
                        sort_order=exercise_order,
                    ))
                    existing.add(identifier)
                    stats["exercises_created"] += 1

            declared_book_count = book_data.get("exercise_count")
            if schema_version == 1:
                seed_count = sum(
                    len(group)
                    for chapter_data in chapters_data
                    for group in chapter_data.get("exercise_groups", {}).values()
                )
            else:
                seed_count = sum(len(chapter_data.get("exercises", [])) for chapter_data in chapters_data)
            if declared_book_count is not None and int(declared_book_count) != seed_count:
                raise ValueError(
                    f"Exercise count mismatch for {title}: declared {declared_book_count}, found {seed_count}."
                )

        summary = payload.get("summary", {})
        if summary.get("books") is not None and int(summary["books"]) != len(books_data):
            raise ValueError("Top-level book count does not match the books list.")
        declared_total = summary.get("total_exercises")
        if declared_total is not None and int(declared_total) != total_seed_identifiers:
            raise ValueError(
                f"Top-level exercise count mismatch: declared {declared_total}, "
                f"found {total_seed_identifiers}."
            )
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    stats["books_processed"] = len(books_data)
    return stats


def register_cli(app):
    @app.cli.command("import-exercises")
    @click.argument("json_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
    @with_appcontext
    def import_exercises_command(json_path):
        """Import a subject, book, chapters, and exercise identifiers."""
        try:
            book, created, skipped = import_exercises(json_path)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Imported {created} exercises into {book.title}; skipped {skipped} existing identifiers.")

    @app.cli.command("import-hibbeler-outline")
    @click.argument("text_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
    @with_appcontext
    def import_hibbeler_outline_command(text_path):
        """Import the provided Hibbeler 15e SI identifier outline."""
        try:
            results = import_hibbeler_outline(text_path)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        for book, created, skipped in results:
            click.echo(
                f"Imported {created} exercises into {book.title}; "
                f"skipped {skipped} existing identifiers."
            )

    @app.cli.command("import-combined-seed")
    @click.argument("json_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
    @with_appcontext
    def import_combined_seed_command(json_path):
        """Upsert books, chapters, and identifiers from a combined seed."""
        try:
            stats = import_combined_seed(json_path)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(
            f"Processed {stats['books_processed']} books; created "
            f"{stats['subjects_created']} subjects, {stats['books_created']} books, "
            f"{stats['chapters_created']} chapters, and {stats['exercises_created']} exercises; "
            f"skipped {stats['exercises_skipped']} existing identifiers."
        )
