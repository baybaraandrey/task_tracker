from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, render_template
from sqlalchemy import case, func

from .. import db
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


@bp.get("")
def index():
    local_timezone = ZoneInfo(current_app.config.get("TIMEZONE", "UTC"))
    today = datetime.now(local_timezone).date()
    solved_dates = [
        (solved_at if solved_at.tzinfo else solved_at.replace(tzinfo=timezone.utc))
        .astimezone(local_timezone).date()
        for (solved_at,) in
        db.session.query(Exercise.solved_at)
        .filter(Exercise.solved.is_(True), Exercise.solved_at.is_not(None))
        .all()
    ]
    activity_counts = Counter(solved_dates)
    heatmap_days, month_labels, heatmap_start = build_heatmap(activity_counts, today)
    current_streak, longest_streak = calculate_streaks(activity_counts, today)

    total = Exercise.query.count()
    solved = Exercise.query.filter(Exercise.solved.is_(True)).count()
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
