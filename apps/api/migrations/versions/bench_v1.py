"""Add revision-scoped bench evidence without mutating historical assemblies."""
from alembic import op
revision="bench_v1"
down_revision="conversation_v1"


def upgrade():
    from app.core.bench import Entry
    Entry.__table__.create(op.get_bind(),checkfirst=True)


def downgrade():
    from app.core.bench import Entry
    Entry.__table__.drop(op.get_bind())
