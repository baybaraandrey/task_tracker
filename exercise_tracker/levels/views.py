import json
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy import null, text
from sqlalchemy.dialects.sqlite import insert

from .. import db
from . import collection, discovery, lessons, research, schema as s
from .metadata import PROMPT, SKILLS, clean, digest, inputs, parse_json, provider_preview, suggest, validate
from .planning import plan, benchmark_error, benchmark_template, catalog, scopes
from .scoring import VERSION, level

bp = Blueprint("levels", __name__, url_prefix="/statistics")


def settings():
    return db.session.execute(s.settings.select()).one()


def back():
    return redirect(url_for("statistics.index"))


def save(table, **values):
    stmt = insert(table).values(**values)
    db.session.execute(stmt.on_conflict_do_update(index_elements=list(table.primary_key),
                                                  set_=values))


@bp.before_request
def serialize():
    if request.method == "POST" and request.endpoint != "levels.review":
        request.form  # Parse the request before taking the SQLite write lock.
        # Serialize preview verification with exercise writes, including other workers.
        db.session.execute(s.settings.update().values(id=1))


@bp.errorhandler(ValueError)
def invalid(error):
    db.session.rollback()
    return render_template("error.html", message=str(error)[:350]), 400


@bp.post("/plan")
def preferences():
    form = request.form
    if "goal" in form:
        goal = int(form["goal"] or 0)
        if not 0 <= goal <= 1000:
            raise ValueError("Choose a level from 1 through 1000.")
        db.session.execute(s.settings.update().values(goal=goal or None, celebrated=None))
    else:
        pace = int(form.get("pace", "0"))
        scope = form.get("scope", "")
        choices = scopes()
        if scope == "mixed":
            selected = sorted(set(form.getlist("subjects")))
            if not selected or any(k not in choices or not k.startswith("subject:") for k in selected):
                raise ValueError("Choose one or more subjects for your mixed route.")
            scope = ",".join(selected)
        elif scope not in choices and scope not in {f"chapter:{k}" for k in catalog()}:
            raise ValueError("Choose an existing route.")
        if not 1 <= pace <= 1000:
            raise ValueError("Choose 1–1000 exercises per week.")
        db.session.execute(s.settings.update().values(scope=scope, pace=pace))
    db.session.commit()
    return back()


@bp.post("/benchmark")
def benchmark():
    data = None
    if "clear" not in request.form:
        data = parse_json(request.form.get("data", ""))
        tz = ZoneInfo(current_app.config.get("TIMEZONE", "UTC"))
        scope = settings().scope or "all"
        error = benchmark_error(data, benchmark_template(scope, datetime.now(tz).date(), str(tz)))
        if error or scope == "removed":
            raise ValueError(error or "Choose a valid scope.")
    db.session.execute(s.settings.update().values(benchmark=data or null()))
    db.session.commit()
    return back()


def exercise_weight(key):
    return db.session.execute(text("""
        SELECT w.*,p.xp awarded,p.reason previous_reason,p.source previous_source,p.active
        FROM practice_weight w LEFT JOIN practice_credit p ON p.exercise_id=w.exercise_id
        WHERE w.exercise_id=:id"""), {"id": key}).one()


def xp_value(value):
    if value not in {str(x) for x in range(10, 31)}:
        raise ValueError("Use a coefficient between 1.0 and 3.0.")
    return int(value)


@bp.post("/override/<int:key>")
def override(key):
    if not db.session.scalar(text("SELECT id FROM exercise WHERE id=:id"), {"id": key}):
        raise ValueError("Exercise missing.")
    if request.form.get("xp"):
        save(s.overrides, exercise_id=key, xp=xp_value(request.form["xp"]),
             reason=clean(request.form.get("reason")))
    else:
        db.session.execute(s.overrides.delete().where(s.overrides.c.exercise_id == key))
    db.session.commit()
    return redirect(url_for("exercises.detail", exercise_id=key))


@bp.get("/weights")
def weights():
    return render_template("statistics/weights.html", chapters=catalog(), selected=request.args.get("id", type=int))


@bp.post("/weights/<int:key>")
def manual(key):
    item = catalog().get(key)
    if not item:
        raise ValueError("Unknown chapter.")
    if "unlock" in request.form:
        db.session.execute(s.chapters.update().where(s.chapters.c.chapter_id == key).values(locked=False))
    elif "reset" in request.form:
        db.session.execute(s.chapters.delete().where(s.chapters.c.chapter_id == key))
    else:
        save(s.chapters, chapter_id=key, xp=xp_value(request.form["xp"]), reason=clean(request.form.get("reason")),
             details={**item["details"], "edited": True}, source="manual", locked=True)
    db.session.commit()
    return redirect(url_for("levels.weights", id=key, _anchor=f"chapter-{key}"))


@bp.get("/weights/export")
def export():
    data = [inputs(c) for c in catalog().values() if not c["locked"]]
    return current_app.response_class(json.dumps(dict(prompt=PROMPT, tags=SKILLS, chapters=data), indent=2),
                                      mimetype="application/json",
                                      headers={"Content-Disposition": "attachment; filename=chapters.json"})


@bp.post("/weights/review")
def review():
    chapters = catalog()
    model = "local-v1"
    if "data" in request.form:
        batch = parse_json(request.form["data"])
        if not isinstance(batch, dict) or set(batch) != {"model", "items"}:
            raise ValueError("Provide a model name and items.")
        model = "offline / " + clean(batch["model"], 80)
        items = validate(batch["items"], chapters)
    else:
        key = request.form.get("id")
        selected = [c for c in chapters.values() if not c["locked"] and
                    (str(c["chapter_id"]) == key if key else not c["xp"])][:300]
        if not selected:
            raise ValueError("No eligible chapters selected.")
        if "provider" in request.form:
            provider = current_app.config.get("EFFORT_PROVIDER")
            model = clean(current_app.config.get("EFFORT_MODEL"), 80)
            items = validate(provider_preview(provider, model, selected), chapters)
        else:
            items = validate([suggest(json.dumps(inputs(c), sort_keys=True)) for c in selected], chapters)
    preview = [{"item": item, "hash": digest(inputs(chapters[item["chapter_id"]]))} for item in items]
    return render_template("statistics/review.html", preview=preview, model=model, chapters=chapters)


@bp.post("/weights/apply")
def apply():
    chapters = catalog()
    model = clean(request.form.get("model"), 100)
    approved = []
    for key in request.form.getlist("accept"):
        item = parse_json(request.form.get("item-" + key, ""))
        if not isinstance(item, dict) or str(item.get("chapter_id")) != key:
            raise ValueError("Invalid estimate.")
        approved.append(item)
    for item in validate(approved, chapters):
        key = item["chapter_id"]
        fingerprint = digest(inputs(chapters[key]))
        if fingerprint != request.form.get(f"hash-{key}"):
            raise ValueError("Chapter changed. Request a new estimate.")
        save(s.chapters, chapter_id=key, xp=item["weight_tenths"], reason=item["reason"],
             source=model, locked=True, details=dict(item, prompt=PROMPT, model=model, input_hash=fingerprint))
    db.session.commit()
    flash("Selected estimates approved and locked. Existing credits are unchanged.", "success")
    return back()


@bp.route("/revalue", methods=["GET", "POST"])
def revalue():
    config = settings()
    rows = db.session.execute(text("""
        SELECT p.exercise_id,p.active,p.xp,p.source,p.reason,p.version,w.xp proposed,
               w.reason new_reason,w.source new_source,e.identifier
        FROM practice_credit p JOIN practice_weight w ON w.exercise_id=p.exercise_id
        JOIN exercise e ON e.id=p.exercise_id ORDER BY p.exercise_id
    """)).all()
    old = sum(r.xp for r in rows if r.active)
    new = sum(r.proposed for r in rows if r.active)
    changed = [r for r in rows if r.xp != r.proposed]
    token = digest([list(row) for row in rows])
    if request.method == "POST":
        if request.form.get("token") != token:
            raise ValueError("Preview expired. Review the new totals first.")
        if "undo" in request.form:
            if not config.undo:
                raise ValueError("Nothing to undo.")
            updates = config.undo
            undo = null()
        else:
            if not changed or request.form.get("confirm") != "yes":
                raise ValueError("Confirm the preview before changing awards.")
            undo = [dict(key=r.exercise_id, xp=r.xp, source=r.source, reason=r.reason, version=r.version)
                    for r in changed]
            updates = [dict(key=r.exercise_id, xp=r.proposed, source=r.new_source, reason=r.new_reason,
                            version=VERSION) for r in changed]
        previous_high = discovery.highest()
        # Apply reductions first so a mixed batch cannot discover a transient peak.
        active = {r.exercise_id: r.xp for r in rows if r.active}
        updates.sort(key=lambda item: item["xp"] - active.get(item["key"], item["xp"]))
        db.session.execute(text("""UPDATE practice_credit SET xp=:xp,source=:source,reason=:reason,
                                 version=:version WHERE exercise_id=:key"""), updates)
        db.session.execute(s.settings.update().values(undo=undo))
        s.verify(db.session.connection())
        after = discovery.highest()
        db.session.commit()
        collection.celebrate(previous_high, after)
        return back()
    audit = db.session.execute(s.events.select().order_by(s.events.c.id.desc()).limit(30)).all()
    return render_template("statistics/revalue.html", old=old, new=new, before=level(old),
                           after=level(new), changed=changed, token=token, audit=audit, undo=config.undo)


def current_plan():
    tz = ZoneInfo(current_app.config.get("TIMEZONE", "UTC"))
    return plan(settings(), datetime.now(tz).date(), tz)


def invalidate_plan():
    db.session.execute(s.settings.update().values(revision=s.settings.c.revision + 1))


@bp.post("/interest")
def interest():
    choice = request.form.get("interest")
    if choice not in lessons.INTERESTS:
        raise ValueError("Choose an available interest.")
    save(lessons.preferences, learner=research.LEARNER, interest=choice)
    invalidate_plan()
    db.session.commit()
    return redirect(url_for("statistics.index", _anchor="learning-path"))


@bp.post("/assessment")
def assessment():
    research.record(request.form)
    db.session.commit()
    flash("Result removed." if "delete" in request.form else "Self-reported result saved.", "success")
    item = request.form.get("item")
    return redirect(url_for("statistics.index", result=item, _anchor="adult" if item == research.PEW else "related"))


@bp.route("/lesson/<key>", methods=["GET", "POST"])
def lesson(key):
    path = current_plan()
    topic = path["chart"]["topics"].get(key)
    if not topic:
        raise ValueError("This topic is no longer on your route.")
    if request.method == "POST":
        chapter, section = key.split(":")
        if request.form.get("fingerprint") != topic["fingerprint"] or request.form.get("interest") != path["interest"]:
            raise ValueError("The lesson changed. Open it again to review.")
        identity = dict(chapter_id=int(chapter), section=section, interest=path["interest"],
                        fingerprint=topic["fingerprint"])
        if "reset" in request.form:
            db.session.execute(lessons.edits.delete().filter_by(**identity))
        else:
            save(lessons.edits, **identity, content=lessons.reviewed(request.form))
        invalidate_plan()
        db.session.commit()
        return redirect(url_for("statistics.index", _anchor="learning-path"))
    return render_template("statistics/lesson.html", topic=topic, fields=lessons.FIELDS,
                           interest=path["interest"], items=research.ITEMS)
