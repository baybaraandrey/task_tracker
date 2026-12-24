"""Published aggregates and optional results for this installation's one learner."""
from datetime import datetime
from zoneinfo import ZoneInfo

import sqlalchemy as sa
from flask import current_app

from .. import db
from .schema import table

TIMSS = "timss-advanced-mathematics-2015"
PEW = "pew-science-2019-01"
REPORT = {
    "assessment": TIMSS, "study": "2015", "population": "Advanced maths students",
    "publisher": "Cappelen Damm Akademisk / University of Oslo researchers, 2017",
    "url": "https://cdforskning.no/cdf/catalog/download/26/104/618",
    "university": "https://www.uv.uio.no/ils/forskning/prosjekter/timss-advanced/bilder/trykk-timss_matematikk_2017.pdf",
    "metric": "Percentage awarded credit among all participants given the item, including omissions. "
              "The international average is the published average across countries.",
}
ITEMS = {
    "MA33214": dict(tag="continuity", title="Justify continuity at a point", norway=8, international=22,
                    question=166, page=166, prompt="Does the limit agree with the point value? Give a justification."),
    "MA23206": dict(tag="derivative-sign", title="Read the sign of a derivative from a graph",
                    norway=73, international=64, question=156, page=157,
                    prompt="Where is the graph rising, and what does that say about the derivative?"),
    "MA33007": dict(tag="limit-infinity", title="Find a rational function’s limit at infinity",
                    norway=37, international=54, question=164, page=165,
                    prompt="Which terms determine the limit as the input grows?"),
}
SCIENCE = dict(assessment=PEW, publisher="Pew Research Center", study="7–21 January 2019",
               population="U.S. adults", sample=4464, mean=6.7, median=7, questions=11,
               metric="Number correct out of 11 general science questions",
               quiz="https://www.pewresearch.org/science/quiz/science-knowledge-quiz/",
               url="https://www.pewresearch.org/science/2019/03/28/what-americans-know-about-science/")
MODES = {"first": "First unaided attempt", "assisted": "Assisted", "review": "Review"}
# As with XP, one SQLite database represents one learner. Never take a learner ID from a form.
LEARNER = 1
attempts = table("assessment_attempt",
                 sa.Column("id", sa.Integer, primary_key=True),
                 sa.Column("learner", sa.ForeignKey("practice_settings.id", ondelete="CASCADE"), nullable=False),
                 sa.Column("assessment", sa.Text, nullable=False), sa.Column("item", sa.Text, nullable=False),
                 sa.Column("mode", sa.Text, nullable=False), sa.Column("score", sa.Integer, nullable=False),
                 sa.Column("day", sa.Date, nullable=False),
                 sa.CheckConstraint("score BETWEEN 0 AND 11"))
sa.Index("single_first_attempt", attempts.c.learner, attempts.c.assessment, attempts.c.item,
         unique=True, sqlite_where=attempts.c.mode == "first")


def results():
    maths = {key: {} for key in ITEMS}
    adult = []
    query = attempts.select().where(attempts.c.learner == LEARNER).order_by(attempts.c.id.desc())
    for row in db.session.execute(query):
        if row.assessment == PEW:
            adult.append(row)
        elif row.assessment == TIMSS and row.item in maths:
            maths[row.item][row.mode] = row
    matched = [key for key, rows in maths.items() if "first" in rows]
    return dict(items=ITEMS, report=REPORT, science=SCIENCE, maths=maths, adult=adult, modes=MODES,
                first=next((r for r in adult if r.mode == "first"), None),
                count=len(matched), correct=sum(maths[k]["first"].score for k in matched),
                norway=sum(ITEMS[k]["norway"] for k in matched)/100,
                international=sum(ITEMS[k]["international"] for k in matched)/100)


def record(form):
    item, mode = form.get("item"), form.get("mode")
    science = item == PEW
    if (not science and item not in ITEMS) or mode not in (("first", "retry") if science else MODES):
        raise ValueError("Unknown assessment or attempt type.")
    a = attempts.c
    query = attempts.select().where(a.learner == LEARNER, a.item == item,
                                    a.assessment == (PEW if science else TIMSS), a.mode == mode)
    key = form.get("id")
    if key:
        query = query.where(a.id == int(key))
    old = db.session.execute(query).first()
    if key and not old:
        raise ValueError("This result is no longer available.")
    if "delete" in form:
        if not key:
            raise ValueError("Choose a result to remove.")
        db.session.execute(attempts.delete().where(a.id == old.id, a.learner == LEARNER))
        return
    limit = SCIENCE["questions"] if science else 1
    if form.get("score") not in {str(i) for i in range(limit+1)}:
        raise ValueError(f"Enter a whole number from 0 to {limit}.")
    score = int(form["score"])
    if key:
        db.session.execute(attempts.update().where(a.id == old.id, a.learner == LEARNER).values(score=score))
        return
    if old and mode != "retry":
        raise ValueError("Use the existing result to make a correction.")
    if mode == "retry" and not results()["first"]:
        raise ValueError("Record the first result before adding a retry.")
    day = datetime.now(ZoneInfo(current_app.config.get("TIMEZONE", "UTC"))).date()
    db.session.execute(attempts.insert().values(learner=LEARNER, assessment=PEW if science else TIMSS,
                                                item=item, mode=mode, score=score, day=day))
