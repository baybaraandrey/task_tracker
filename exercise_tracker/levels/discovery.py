"""Permanent discoveries for the single learner represented by practice_settings."""
import sqlalchemy as sa

from .. import db
from .schema import C, I, NOW, table
from .scoring import THRESHOLDS, level

thresholds = table("creature_threshold", C("level", I, primary_key=True),
                   C("xp", I, nullable=False, unique=True))
balance = table("creature_balance", C("learner", I, sa.ForeignKey("practice_settings.id",
                ondelete="CASCADE"), primary_key=True), C("xp", I, nullable=False))
history = table("creature_discovery", C("learner", I, sa.ForeignKey("practice_settings.id",
                ondelete="CASCADE"), primary_key=True),
                C("level", I, sa.ForeignKey("creature_threshold.level"), primary_key=True),
                C("discovered_at", sa.DateTime))

# Index the threshold range instead of re-summing the library for every row of an import.
deltas = {"insert": "NEW.xp*NEW.active", "delete": "-OLD.xp*OLD.active",
          "update": "NEW.xp*NEW.active-OLD.xp*OLD.active"}
total = "SELECT coalesce(sum(xp),0) FROM practice_credit WHERE active"


def verify(connection):
    xp = connection.exec_driver_sql(total).scalar()
    levels = connection.exec_driver_sql(
        "SELECT level FROM creature_discovery WHERE learner=1 ORDER BY level").scalars().all()
    if (connection.exec_driver_sql("SELECT xp FROM creature_balance WHERE learner=1").scalar() != xp
            or len(levels) < level(xp) or levels != list(range(1, len(levels)+1))
            or tuple(connection.exec_driver_sql(
                "SELECT xp FROM creature_threshold ORDER BY level").scalars()) != THRESHOLDS):
        raise ValueError("Inconsistent practice collection")


def install(connection):
    for item in (thresholds, balance, history):
        item.create(connection, checkfirst=True)
    connection.exec_driver_sql("INSERT OR IGNORE INTO creature_threshold VALUES (?,?)",
                               list(enumerate(THRESHOLDS, 1)))
    connection.exec_driver_sql(f"INSERT OR IGNORE INTO creature_balance VALUES (1,({total}))")
    # NULL means present at upgrade, without inferring a historical date or celebrating.
    connection.exec_driver_sql(f"""INSERT OR IGNORE INTO creature_discovery
        SELECT 1,level,NULL FROM creature_threshold WHERE xp<=({total})""")
    for action, delta in deltas.items():
        connection.exec_driver_sql(f"""CREATE TRIGGER IF NOT EXISTS discover_{action}
            AFTER {action} ON practice_credit WHEN ({delta})<>0 BEGIN
            INSERT INTO creature_discovery
            SELECT 1,level,{NOW} FROM creature_threshold
            WHERE xp<=(SELECT xp FROM creature_balance WHERE learner=1)+({delta})
              AND level>(SELECT max(level) FROM creature_discovery WHERE learner=1);
            UPDATE creature_balance SET xp=xp+({delta}) WHERE learner=1;
            END""")
    verify(connection)


def remove(connection):
    on_drop(None, connection)
    for item in (history, balance, thresholds):
        item.drop(connection, checkfirst=True)


@sa.event.listens_for(db.metadata, "after_create")
def on_create(metadata, connection, **kwargs):
    install(connection)


@sa.event.listens_for(db.metadata, "before_drop")
def on_drop(metadata, connection, **kwargs):
    for action in deltas:
        connection.exec_driver_sql("DROP TRIGGER IF EXISTS discover_" + action)


def highest():
    return db.session.scalar(sa.select(sa.func.max(history.c.level)).where(history.c.learner == 1))
