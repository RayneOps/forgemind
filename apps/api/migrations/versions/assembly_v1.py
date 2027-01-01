"""Add immutable project snapshots without touching existing evidence."""
from alembic import op
from app.core.snapshots import Snapshot

revision = "assembly_v1"
down_revision = "core_v1"


def upgrade():
    Snapshot.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    Snapshot.__table__.drop(op.get_bind())
