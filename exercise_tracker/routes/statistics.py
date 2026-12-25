from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import Blueprint, abort, jsonify, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy import case, func

from .. import db
from ..levels import collection, minds, schema
from ..levels.progress import learning_path
from ..levels.scoring import CAP
from ..models import Book, Chapter, Exercise, Subject


bp = Blueprint("statistics", __name__, url_prefix="/statistics")


def activity_level(count):
    if count == 0:
        return 0
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 6:
        return 3
    return 4


def calculate_streaks(activity_dates, today):
    activity_dates = set(activity_dates)
    cursor = today if today in activity_dates else today - timedelta(days=1)
    current = 0
    while cursor in activity_dates:
        current += 1
        cursor -= timedelta(days=1)

    longest = 0
    run = 0
    previous = None
    for activity_date in sorted(activity_dates):
        run = run + 1 if previous and activity_date == previous + timedelta(days=1) else 1
        longest = max(longest, run)
        previous = activity_date
    return current, longest


def build_heatmap(activity_counts, today):
    start = today - timedelta(days=today.weekday()) - timedelta(weeks=52)
    days = []
    month_labels = [{"column": 1, "label": start.strftime("%b")}]
    labeled_months = {(start.year, start.month)}

    for offset in range(53 * 7):
        day = start + timedelta(days=offset)
        week_column = offset // 7 + 1
        month_key = (day.year, day.month)
        if day.day == 1 and month_key not in labeled_months:
            month_labels.append({"column": week_column, "label": day.strftime("%b")})
            labeled_months.add(month_key)
        count = activity_counts.get(day, 0) if day <= today else 0
        days.append({
            "date": day,
            "count": count,
            "level": activity_level(count),
            "future": day > today,
        })
    return days, month_labels, start


def build_learning_curve(rows, today, local_timezone):
    """Reconstruct daily totals from exercises still in the library."""
    def local_day(timestamp):
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return timestamp.astimezone(local_timezone).date()

    additions = Counter()
    completions = Counter()
    undated = Counter()
    for created_at, solved, solved_at in rows:
        added = min(local_day(created_at), today)
        if solved and solved_at:
            completed = min(local_day(solved_at), today)
            completions[completed] += 1
            added = min(added, completed)
        elif solved:
            # Legacy solves count toward progress but not dated streaks.
            undated[added] += 1
        additions[added] += 1

    points = []
    total = solved = 0
    day = min(additions, default=today)
    while additions and day <= today:
        total += additions[day]
        solved += completions[day] + undated[day]
        points.append({"date": day.isoformat(), "total": total, "solved": solved})
        day += timedelta(days=1)
    return points, completions


def progress_rows(group_columns, query):
    rows = []
    for row in query.all():
        total = row.total or 0
        solved = row.solved or 0
        values = {column: getattr(row, column) for column in group_columns}
        values.update({
            "total_exercises": total,
            "solved_exercises": solved,
            "completion_percentage": (solved / total * 100) if total else 0,
        })
        rows.append(values)
    return rows


@bp.post("/plan")
def pin():
    raw = request.form.get("goal")
    goal = request.form.get("goal", type=int) if raw != "" else 0
    if goal is None or not 0 <= goal <= CAP:
        abort(400)
    db.session.execute(schema.settings.update().where(schema.settings.c.id == 1).values(
        goal=goal or None, celebrated=None))
    db.session.commit()
    return redirect(url_for("statistics.index", _anchor="learning-path"))


@bp.get("")
def index():
    local_timezone = ZoneInfo(current_app.config.get("TIMEZONE", "UTC"))
    today = datetime.now(local_timezone).date()
    prefs = schema.settings.c
    config = db.session.execute(db.select(prefs.goal, prefs.celebrated).where(prefs.id == 1)).one()
    path = learning_path(config.goal, today, local_timezone)
    if config.goal and config.goal <= path["level"] and config.celebrated != config.goal:
        result = db.session.execute(schema.settings.update().where(
            schema.settings.c.celebrated.is_(None), schema.settings.c.goal == config.goal
        ).values(celebrated=config.goal))
        db.session.commit()
        if result.rowcount:
            flash(f"Goal reached! Level {config.goal} complete.", "success")
    counts = db.session.execute(db.select(Exercise.created_at, Exercise.solved, Exercise.solved_at))
    curve, activity_counts = build_learning_curve(counts, today, local_timezone)
    heatmap_days, month_labels, heatmap_start = build_heatmap(activity_counts, today)
    current_streak, longest_streak = calculate_streaks(activity_counts, today)

    total = curve[-1]["total"] if curve else 0
    solved = curve[-1]["solved"] if curve else 0
    subject_progress = progress_rows(
        ("id", "name"),
        db.session.query(
            Subject.id.label("id"),
            Subject.name.label("name"),
            func.count(Exercise.id).label("total"),
            func.count(case((Exercise.solved.is_(True), 1))).label("solved"),
        )
        .outerjoin(Book, Book.subject_id == Subject.id)
        .outerjoin(Chapter, Chapter.book_id == Book.id)
        .outerjoin(Exercise, Exercise.chapter_id == Chapter.id)
        .group_by(Subject.id, Subject.name)
        .order_by(Subject.name),
    )
    book_progress = progress_rows(
        ("id", "display_title", "subject_name"),
        db.session.query(
            Book.id.label("id"),
            func.coalesce(Book.short_title, Book.title).label("display_title"),
            Subject.name.label("subject_name"),
            func.count(Exercise.id).label("total"),
            func.count(case((Exercise.solved.is_(True), 1))).label("solved"),
        )
        .join(Subject, Subject.id == Book.subject_id)
        .outerjoin(Chapter, Chapter.book_id == Book.id)
        .outerjoin(Exercise, Exercise.chapter_id == Chapter.id)
        .group_by(Book.id, Book.short_title, Book.title, Subject.name, Book.sort_order)
        .order_by(Book.sort_order, Book.title),
    )

    return render_template(
        "statistics/index.html",
        practice=next_practice(path), path=path, guide=collection.guide(path), award=collection.announcement(),
        curve=curve,
        total=total,
        solved=solved,
        percentage=(solved / total * 100) if total else 0,
        today_count=activity_counts.get(today, 0),
        week_count=sum(
            count for activity_date, count in activity_counts.items()
            if today - timedelta(days=6) <= activity_date <= today
        ),
        month_count=sum(
            count for activity_date, count in activity_counts.items()
            if today - timedelta(days=29) <= activity_date <= today
        ),
        current_streak=current_streak,
        longest_streak=longest_streak,
        heatmap_days=heatmap_days,
        month_labels=month_labels,
        heatmap_start=heatmap_start,
        today=today,
        subjects=subject_progress,
        books=book_progress,
    )


@bp.get("/creatures/<int:n>")
def portrait(n):
    if not 1 <= n <= len(collection.catalog()):
        abort(404)
    if request.args.get("pair"):
        return jsonify(creature=collection.creature(n), character=minds.card(n, compact=True))
    return jsonify(collection.creature(n))


@bp.get("/creatures")
def gallery():
    return jsonify([{key: item[key] for key in ("level", "name", "thumb", "alt")}
                    for item in collection.catalog()])


@bp.get("/characters")
def characters():
    return jsonify([minds.card(n, compact=True) for n in range(CAP + 1)])


@bp.get("/characters/<int:n>")
def character(n):
    if n > CAP:
        abort(404)
    row = minds.card(n)
    if n:
        row["companion"] = collection.creature(n)["name"]
    return jsonify(row)


def next_practice(path):
    """Resume the latest chapter first, following the library order and actual credit weights."""
    last = path["last"]
    gap = path.get("next_gap", 0)
    # Even the smallest award is 10 XP. One extra row suffices at the cap.
    rows = db.session.execute(db.text("""
        SELECT e.id, e.identifier, coalesce(b.short_title,b.title) book, coalesce(c.xp,w.xp) xp
        FROM exercise e JOIN chapter h ON e.chapter_id=h.id JOIN book b ON b.id=h.book_id
        JOIN practice_weight w ON w.exercise_id=e.id
        LEFT JOIN practice_credit c ON c.exercise_id=e.id
        WHERE e.solved=0
        ORDER BY (h.id=:chapter) DESC, (b.id=(SELECT book_id FROM chapter WHERE id=:chapter)) DESC,
                 b.sort_order,b.title,b.id,h.sort_order,h.id,e.sort_order,e.id LIMIT :limit
    """), {"chapter": last.chapter_id if last else None, "limit": max(1, (gap+9)//10)}).all()
    if not rows:
        return None
    count = total = 0
    for row in rows:
        count += 1
        total += row.xp
        if total >= gap:
            break
    return dict(exercise=rows[0], remaining=count if gap and total >= gap else None)
