"""Add practice-v1 credit ledger and planning preferences."""
from alembic import op
from exercise_tracker.levels.schema import install, remove

revision = '72f97edbb9c1'
down_revision = 'afbb00d48369'
branch_labels = None
depends_on = None


def upgrade():
    install(op.get_bind())


def downgrade():
    remove(op.get_bind())
