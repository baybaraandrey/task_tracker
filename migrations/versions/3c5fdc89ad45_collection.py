"""Backfill permanent discoveries at the current global practice level."""
from alembic import op
from exercise_tracker.levels import discovery

revision = "3c5fdc89ad45"
down_revision = "c8ae41dc920b"
branch_labels = None
depends_on = None


def upgrade():
    discovery.install(op.get_bind())


def downgrade():
    discovery.remove(op.get_bind())
