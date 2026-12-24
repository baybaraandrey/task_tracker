import re

from flask import flash
from sqlalchemy.exc import IntegrityError

from .. import db


def slugify(value):
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "subject"


def unique_slug(name, subject_id=None):
    from ..models import Subject

    base = slugify(name)
    candidate = base
    suffix = 2
    while True:
        query = Subject.query.filter_by(slug=candidate)
        if subject_id is not None:
            query = query.filter(Subject.id != subject_id)
        if not query.first():
            return candidate
        candidate = f"{base}-{suffix}"
        suffix += 1


def commit_or_flash(message="That value already exists."):
    try:
        db.session.commit()
        return True
    except IntegrityError:
        db.session.rollback()
        flash(message, "error")
        return False
