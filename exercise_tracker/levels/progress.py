"""Read actual awards and history without estimating any future work."""
from collections import Counter
from datetime import timezone
import re

from sqlalchemy import func, select

from .. import db
from ..models import Book, Chapter, Exercise
from . import schema as s
from .scoring import CAP, THRESHOLDS, level, position, targets


def summary(xp):
    current = level(xp)
    result = dict(xp=xp, level=current, position=position(xp))
    if current < CAP:
        base, end = THRESHOLDS[current-1:current+1]
        result.update(next_level=current+1, next_gap=end-xp, within=xp-base, interval=end-base)
    return result


def current_summary():
    total = select(func.sum(s.credits.c.xp)).where(s.credits.c.active)
    return summary(db.session.scalar(total) or 0)


def learning_path(goal, today, tz):
    # Keep the original solve order, including undated opening credits first.
    rows = db.session.execute(
        select(Exercise.id, Exercise.identifier, Exercise.solved_at, s.credits.c.xp,
               Chapter.id.label("chapter_id"), Chapter.number, Chapter.title, Book.title.label("book"))
        .select_from(s.credits).join(Exercise).join(Chapter).join(Book)
        .where(s.credits.c.active).order_by(Exercise.solved_at, Exercise.id)
    ).all()
    labels, records = {}, []
    for row in rows:
        match = re.match(r"^(\d+\.\d+)[-.:]", row.identifier)
        section = match[1] if match else ""
        key = f"{row.chapter_id}:{section}"
        if key not in labels:
            label = f"{row.book} · {row.number} {row.title or ''}".rstrip()
            labels[key] = label + (f" · §{section}" if section else "")
        records.append([key, row.identifier, row.id, row.xp])

    awards = [row.xp for row in rows]
    path = summary(sum(awards))
    current = path["level"]
    target = goal if goal and current < goal <= CAP else min(current + 1, CAP)
    return dict(**path, goal=goal, target=target, last=rows[-1] if rows and rows[-1].solved_at else None,
                chart=dict(levels=targets(awards), records=records, labels=labels,
                           timeline=timeline(tz), today=today.isoformat(), current=current,
                           position=path["position"], xp=path["xp"], target=target))


def timeline(tz):
    """End-of-day balances from the ledger, including corrections."""
    changes = Counter()
    opening = 0
    for at, delta in db.session.execute(select(s.events.c.at, s.events.c.delta)):
        if at is None:
            opening += delta
        else:
            changes[at.replace(tzinfo=timezone.utc).astimezone(tz).date()] += delta
    balance = opening
    points = []
    for day, delta in sorted(changes.items()):
        balance += delta
        points.append([day.isoformat(), position(balance), balance])
    return dict(opening=opening, points=points)
