from collections import Counter
from datetime import timedelta, timezone
from itertools import accumulate
from math import isfinite
from statistics import quantiles
import re

from flask import current_app
from sqlalchemy import DateTime, Integer, Text, select, text

from .. import db
from ..models import Subject, Book, Chapter, Exercise
from . import lessons, schema as s
from .research import LEARNER
from .metadata import clean, teaching
from .scoring import CAP, level, position, targets


def catalog():
    rows = db.session.execute(select(
        Chapter.id.label("chapter_id"), Chapter.number, Chapter.title, Book.id.label("book_id"),
        Book.title.label("book"), Book.author, Book.edition, Subject.id.label("subject_id"),
        Subject.name.label("subject"), s.chapters.c.xp, s.chapters.c.details,
        s.chapters.c.reason, s.chapters.c.locked, s.chapters.c.source,
    ).select_from(Chapter).join(Book).join(Subject).outerjoin(s.chapters)
        .order_by(Subject.name, Book.sort_order, Book.id, Chapter.sort_order, Chapter.id))
    result = {}
    for row in rows.mappings():
        item = dict(row)
        item["details"] = row.details or {}
        for key in ("author", "edition", "title"):
            item[key] = row[key] or ""
        item["label"] = f'{row.book} · {row.number} {item["title"]}'
        result[row.chapter_id] = item
    return result


def scopes():
    choices = {"all": "All subjects"}
    for key, name in db.session.query(Subject.id, Subject.name).order_by(Subject.name):
        choices[f"subject:{key}"] = name
    for key, title, edition, subject in db.session.query(Book.id, Book.title, Book.edition, Subject.name).join(Subject):
        choices[f"book:{key}"] = f"{subject} · {title} {edition or ''} (#{key})"
    return choices


def route_scope(scope, chapters):
    choices = scopes()
    choices.update({f"chapter:{k}": f'{v["label"]} (#{k})' for k, v in chapters.items()})
    keys = scope.split(",")
    ids = [k for k, c in chapters.items() if scope == "all" or any(
        f"{kind}:{c[kind + '_id']}" in keys for kind in ("chapter", "book", "subject")
    )]
    return choices, ids, " + ".join(choices.get(k, "Route removed — choose another") for k in keys)


def sample(dates, today):
    # The last 8 complete Monday–Sunday weeks, including inactive weeks.
    monday = today - timedelta(days=today.weekday())
    counts = Counter((monday - d).days for d in dates)
    weeks = [sum(counts[i] for i in range(n * 7 + 1, n * 7 + 8)) for n in range(8)]
    recent = sum(counts[i] for i in range(1, 29)) / 4
    prior = sum(counts[i] for i in range(29, 57)) / 4
    rates = None
    if sum(bool(n) for n in weeks) >= 4 and sum(weeks[:2]):
        low, _, high = quantiles(weeks, method="inclusive")
        rates = [low, high]
    return dict(recent=recent, prior=prior, weeks=weeks, rates=rates,
                start=monday - timedelta(weeks=8), end=monday - timedelta(days=1))


def benchmark_template(scope, today, tz):
    return dict(scope=scope, start=str(today-timedelta(days=28)), end=str(today-timedelta(days=1)),
                timezone=tz, unit="distinct-solves-per-week", excludes_self=True,
                includes_inactive_weeks=True, source="", cohort="", sample_size=None, mean=None, median=None)


def benchmark_error(data, template):
    if data is None:
        return "No aggregate imported."
    if not isinstance(data, dict) or set(data) != set(template):
        return "Use only the fields in the template."
    for key in ("scope", "start", "end", "timezone", "unit", "excludes_self", "includes_inactive_weeks"):
        if type(data[key]) is not type(template[key]) or data[key] != template[key]:
            return f"Incompatible {key}. Use the current template."
    if type(data["sample_size"]) is not int or data["sample_size"] < 20:
        return "At least 20 other learners are required."
    for key in ("mean", "median"):
        value = data[key]
        if key == "median" and value is None:
            continue
        if type(value) not in (float, int) or not 0 <= value <= 1e12 or not isfinite(value):
            return "Supply nonnegative numeric rates."
    try:
        clean(data["source"])
        clean(data["cohort"])
    except ValueError:
        return "Supply a plain-text source and cohort definition."
    return None


def section(identifier):
    match = re.match(r"^(\d+\.\d+)[-.:]", identifier)
    return match[1] if match else ""


def library(revision):
    # One immutable projection per worker. SQLite triggers invalidate across workers and CLI imports.
    cache = current_app.extensions.get("practice_library")
    if cache and cache[0] == revision and not current_app.testing:
        return cache[1]
    chapters = catalog()
    rows = db.session.execute(text("""
        SELECT e.id,e.identifier,e.chapter_id,e.solved_at,e.solved,coalesce(p.xp,w.xp) xp,
               coalesce(p.source,w.source) source,coalesce(p.reason,w.reason) reason,
               p.awarded_at,e.created_at
        FROM exercise e JOIN practice_weight w ON w.exercise_id=e.id
        LEFT JOIN practice_credit p ON p.exercise_id=e.id ORDER BY e.sort_order,e.id
    """).columns(Exercise.id, Exercise.identifier, Exercise.chapter_id, Exercise.solved_at,
                Exercise.solved, xp=Integer, source=Text, reason=Text, awarded_at=DateTime,
                created_at=DateTime)).all()
    current_app.extensions["practice_library"] = revision, (chapters, rows)
    return chapters, rows


def plan(config, today, tz):
    key = (config.revision, today, str(tz), config.goal, config.scope, config.pace, config.benchmark)
    cached = current_app.extensions.get("practice_plan")
    if cached and cached[0] == key and not current_app.testing:
        return cached[1]
    result = build_plan(config, today, tz)
    current_app.extensions["practice_plan"] = key, result
    return result


def build_plan(config, today, tz):
    chapters, rows = library(config.revision)
    scope = config.scope or "all"
    choices, ids, label = route_scope(scope, chapters)
    allowed = set(ids)
    earned = sorted((r for r in rows if r.solved), key=lambda r: (bool(r.solved_at), r.solved_at, r.id))
    last = earned[-1] if earned and earned[-1].solved_at else None
    focus = next((r for r in reversed(earned) if r.chapter_id in allowed and r.solved_at), None)
    evidence = Counter(r.chapter_id for r in earned)
    skills = {tag for key in evidence for tag in chapters[key]["details"].get("skills", [])}
    order = {key: i for i, key in enumerate(ids)}

    blocked = {key for key in ids if set(chapters[key]["details"].get("prerequisites", [])) - skills}
    active_section = section(focus.identifier) if focus else None

    def priority(r):
        same = focus and focus.chapter_id == r.chapter_id
        same_section = same and section(r.identifier) == active_section
        return r.chapter_id in blocked, not same_section, not same, order[r.chapter_id]

    route = sorted((r for r in rows if not r.solved and r.chapter_id in allowed), key=priority)
    xp = sum(r.xp for r in earned)
    current = level(xp)
    possible = level(xp + sum(r.xp for r in route))
    maximum = level(sum(r.xp for r in rows))
    levels = targets(xp, [r.xp for r in earned], [r.xp for r in route])
    interest = db.session.scalar(select(lessons.preferences.c.interest).where(
        lessons.preferences.c.learner == LEARNER)) or "cnc"
    approved = {(r.chapter_id, r.section, r.fingerprint): r.content for r in
                db.session.execute(lessons.edits.select().where(lessons.edits.c.interest == interest))}
    completed = {(r.chapter_id, r.identifier) for r in earned}
    topics, records = {}, []
    for r in earned + route:
        part = section(r.identifier)
        key = f"{r.chapter_id}:{part}"
        if key not in topics:
            chapter = chapters[r.chapter_id]
            topics[key] = dict(label=chapter["label"] + (f" · §{part}" if part else ""),
                               practiced=evidence[r.chapter_id], **teaching(chapter, part))
            pair = {name for name in ("2.7-53", "2.7-54") if (r.chapter_id, name) in completed}
            base = lessons.build(chapter, part, topics[key], pair, interest)
            fingerprint = lessons.fingerprint(chapter, base)
            custom = approved.get((r.chapter_id, part, fingerprint))
            topics[key].update(lesson=custom or base, fingerprint=fingerprint, edited=bool(custom))
            if not custom and base.get("reasoning"):
                topics[key]["alternative"] = lessons.rates(interest, False)
        records.append([key, r.identifier, r.id, r.xp])
    dates = [(r.solved_at if r.solved_at.tzinfo else r.solved_at.replace(tzinfo=timezone.utc))
             .astimezone(tz).date() for r in earned if r.chapter_id in allowed and r.solved_at]
    stats = sample(dates, today)
    template = benchmark_template(scope, today, str(tz))
    next_level = min(CAP, current + 1)
    goal = config.goal
    target = goal if goal and current < goal <= possible else next_level
    history = timeline(tz)
    history["scenario"] = [round(position(value), 4) for value in accumulate(
        (r.xp for r in route[:12000]), initial=xp)]
    next_lesson = None
    if route:
        first_topic = topics[records[len(earned)][0]]
        next_lesson = first_topic["lesson"]
        if "alternative" in first_topic and not any(
            row.chapter_id == route[0].chapter_id and row.identifier in ("2.7-53", "2.7-54")
            for row in earned[levels[next_level-1]["first"]:]
        ):
            next_lesson = first_topic["alternative"]
    return dict(
        next_lesson=next_lesson,
        count_rows=[(r.created_at, r.solved, r.solved_at) for r in rows],
        interest=interest, interests=lessons.INTERESTS,
        xp=xp, level=current, position=position(xp), possible=possible, maximum=maximum,
        next_level=next_level, next_gap=levels[next_level-1]["gap"],
        goal=goal, target=target, last=last, chapters=chapters, route=route[:4],
        available=len(route), total=len(rows), solved=len(earned), choices=choices, scope=scope,
        label=label, pace=config.pace, sample=stats,
        benchmark=config.benchmark, template=template,
        error=benchmark_error(config.benchmark, template),
        chart=dict(timeline=history, levels=levels, records=records, topics=topics, earned=len(earned),
                   xp=xp, current=current, position=position(xp), possible=possible, target=target,
                   today=today.isoformat(), pace=config.pace, rates=stats["rates"]),
    )


def timeline(tz):
    """Actual ledger dates and a separate weekly scenario, never invented solve dates."""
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
