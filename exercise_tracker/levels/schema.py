"""Additive SQLite schema for practice-v1, shared by Alembic and test databases."""
import sqlalchemy as sa
from .. import db
from .scoring import VERSION

C = sa.Column
I = sa.Integer
S = sa.Text


def table(name, *columns):
    return sa.Table(name, db.metadata, *columns)


def key(target):
    return C(target + "_id", I, sa.ForeignKey(target + ".id", ondelete="CASCADE"), primary_key=True)


def weight():
    return C("xp", I, sa.CheckConstraint("typeof(xp)='integer' AND xp BETWEEN 10 AND 30"), nullable=False)


chapters = table("chapter_effort", key("chapter"), weight(), C("reason", S, nullable=False),
                 C("details", sa.JSON, nullable=False), C("source", S, nullable=False),
                 C("locked", sa.Boolean, nullable=False))
overrides = table("exercise_effort", key("exercise"), weight(), C("reason", S, nullable=False))
credits = table("practice_credit", key("exercise"), weight(), C("reason", S, nullable=False),
                C("source", S, nullable=False), C("version", S, nullable=False),
                C("awarded_at", sa.DateTime), C("active", sa.Boolean, nullable=False))
events = table("practice_event", C("id", I, primary_key=True),
               C("exercise_id", I, sa.ForeignKey("exercise.id", ondelete="CASCADE"), nullable=False, index=True),
               C("kind", S), C("at", sa.DateTime), C("delta", I), C("xp", I), C("source", S),
               C("reason", S), C("version", S))
settings = table("practice_settings", C("id", I, primary_key=True), C("goal", I),
                 C("celebrated", I), C("pace", I, nullable=False, server_default="7"),
                 C("scope", S), C("benchmark", sa.JSON), C("undo", sa.JSON),
                 C("revision", I, nullable=False, server_default="0"))
tables = [chapters, overrides, credits, events, settings]

# V2 tables remain mapped so upgrades, downgrades and saved profiles stay compatible.
preferences = table("lesson_preferences", sa.Column("learner", sa.ForeignKey("practice_settings.id"), primary_key=True),
                    sa.Column("interest", sa.Text, nullable=False))
edits = table("lesson_content", sa.Column("chapter_id", sa.ForeignKey("chapter.id", ondelete="CASCADE"), primary_key=True),
              sa.Column("section", sa.Text, primary_key=True), sa.Column("interest", sa.Text, primary_key=True),
              sa.Column("fingerprint", sa.Text, primary_key=True), sa.Column("content", sa.JSON, nullable=False))
milestones = table("practice_milestone", sa.Column("level", sa.Integer, primary_key=True),
                   sa.Column("earned_at", sa.DateTime, nullable=False))

attempts = table("assessment_attempt",
                 sa.Column("id", sa.Integer, primary_key=True),
                 sa.Column("learner", sa.ForeignKey("practice_settings.id", ondelete="CASCADE"), nullable=False),
                 sa.Column("assessment", sa.Text, nullable=False), sa.Column("item", sa.Text, nullable=False),
                 sa.Column("mode", sa.Text, nullable=False), sa.Column("score", sa.Integer, nullable=False),
                 sa.Column("day", sa.Date, nullable=False),
                 sa.CheckConstraint("score BETWEEN 0 AND 11"))
sa.Index("single_first_attempt", attempts.c.learner, attempts.c.assessment, attempts.c.item,
         unique=True, sqlite_where=attempts.c.mode == "first")


# New solves still use the stored override, chapter weight or default award.
VIEW = """CREATE VIEW IF NOT EXISTS practice_weight AS
SELECT e.id exercise_id, coalesce(o.xp,c.xp,10) xp,
 CASE WHEN o.xp IS NOT NULL THEN 'exercise override'
      WHEN c.xp IS NOT NULL THEN 'chapter / ' || c.source ELSE 'neutral' END source,
 coalesce(o.reason,c.reason,'No approved estimate. Standard practice credit.') reason
 FROM exercise e LEFT JOIN exercise_effort o ON o.exercise_id=e.id
 LEFT JOIN chapter_effort c ON c.chapter_id=e.chapter_id"""

AWARD = f"""INSERT INTO practice_credit(exercise_id,xp,source,reason,version,awarded_at,active)
 SELECT e.id,w.xp,w.source,w.reason,'{VERSION}',e.solved_at,1
 FROM exercise e JOIN practice_weight w ON w.exercise_id=e.id
 WHERE e.solved=1 AND NOT EXISTS
 (SELECT 1 FROM practice_credit p WHERE p.exercise_id=e.id)"""

LOG = """INSERT INTO practice_event(exercise_id,kind,at,delta,xp,source,reason,version)
 VALUES(NEW.exercise_id,{kind},{at},{delta},NEW.xp,NEW.source,NEW.reason,NEW.version)"""
NOW = "strftime('%Y-%m-%d %H:%M:%f','now')"
triggers = {
    "practice_first": ("AFTER INSERT ON practice_credit",
                       LOG.format(kind="CASE WHEN NEW.awarded_at IS NULL THEN 'opening' ELSE 'solve' END",
                                  at="NEW.awarded_at", delta="NEW.xp")),
    "practice_change": ("AFTER UPDATE ON practice_credit",
                        LOG.format(kind="""CASE WHEN NEW.active<>OLD.active THEN
                        CASE WHEN NEW.active THEN 'restore' ELSE 'reverse' END ELSE 'revalue' END""",
                                   at=NOW, delta="NEW.xp*NEW.active-OLD.xp*OLD.active")),
    "practice_insert": ("AFTER INSERT ON exercise WHEN NEW.solved=1", AWARD + " AND e.id=NEW.id"),
    "practice_toggle": ("AFTER UPDATE OF solved ON exercise WHEN NEW.solved<>OLD.solved",
                        """UPDATE practice_credit SET active=NEW.solved WHERE exercise_id=NEW.id;
                        """ + AWARD + " AND e.id=NEW.id"),
}
for name in ("exercise", "chapter", "book", "subject", "exercise_effort", "chapter_effort", "practice_credit"):
    for action in ("INSERT", "UPDATE", "DELETE"):
        sql = "UPDATE practice_settings SET revision=revision+1"
        if action == "DELETE" and name == "exercise":
            sql += "; UPDATE practice_settings SET undo=NULL"
        if action == "DELETE" and name in ("chapter", "book", "subject"):
            # SQLite may reuse numeric IDs. Never silently transfer a saved route.
            sql += f"""; UPDATE practice_settings SET scope='removed',benchmark=NULL
            WHERE instr(','||scope||',', ',{name}:'||OLD.id||',')>0"""
        triggers[f"practice_{name}_{action}"] = (f"AFTER {action} ON {name}", sql)


def install(connection):
    for item in tables:
        item.create(connection, checkfirst=True)
    connection.exec_driver_sql("INSERT OR IGNORE INTO practice_settings(id) VALUES (1)")
    connection.exec_driver_sql(VIEW)
    for name, (when, sql) in triggers.items():
        connection.exec_driver_sql(f"CREATE TRIGGER IF NOT EXISTS {name} {when} BEGIN {sql}; END")
    connection.exec_driver_sql(AWARD)
    verify(connection)


def verify(connection):
    errors = connection.exec_driver_sql("""
        SELECT count(*) FROM exercise e LEFT JOIN practice_credit p ON p.exercise_id=e.id
        WHERE e.solved<>coalesce(p.active,0) OR coalesce(p.xp*p.active,0)<>
        coalesce((SELECT sum(delta) FROM practice_event a WHERE a.exercise_id=e.id),0)
    """).scalar()
    if errors or connection.exec_driver_sql("PRAGMA foreign_key_check").first():
        raise ValueError("Inconsistent practice credits or foreign keys")


def remove(connection):
    for name in triggers:
        connection.exec_driver_sql("DROP TRIGGER IF EXISTS " + name)
    connection.exec_driver_sql("DROP VIEW IF EXISTS practice_weight")
    for item in reversed(tables):
        item.drop(connection, checkfirst=True)


@sa.event.listens_for(db.metadata, "after_create")
def on_create(metadata, connection, **kwargs):
    install(connection)


@sa.event.listens_for(db.metadata, "before_drop")
def on_drop(metadata, connection, **kwargs):
    for name in triggers:
        connection.exec_driver_sql("DROP TRIGGER IF EXISTS " + name)
    connection.exec_driver_sql("DROP VIEW IF EXISTS practice_weight")
