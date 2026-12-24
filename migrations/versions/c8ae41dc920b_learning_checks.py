"""Separate self-reported assessment results and reviewed lesson content from XP."""
from alembic import op
from exercise_tracker.levels.lessons import edits, milestones, preferences
from exercise_tracker.levels.research import attempts

revision = "c8ae41dc920b"
down_revision = "72f97edbb9c1"
branch_labels = None
depends_on = None
tables = (attempts, preferences, edits, milestones)


def upgrade():
    for table in tables:
        table.create(op.get_bind(), checkfirst=True)


def downgrade():
    for table in reversed(tables):
        table.drop(op.get_bind(), checkfirst=True)
