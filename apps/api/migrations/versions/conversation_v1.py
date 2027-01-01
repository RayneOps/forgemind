"""Project conversation log referencing the existing snapshot history."""
from alembic import op
from app.core.snapshots import Snapshot

revision = "conversation_v1"
down_revision = "assembly_v1"


def upgrade():
    from app.core.conversation import Turn

    Turn.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    from app.core.conversation import Turn

    Turn.__table__.drop(op.get_bind())
