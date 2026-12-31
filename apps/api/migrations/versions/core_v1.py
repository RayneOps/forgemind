"""Bootstrap missing legacy tables and add revision and job extension tables."""
from alembic import op
from app.core.records import Base,Run,Revision
revision="core_v1"
down_revision=None

def upgrade():
    for table in Base.metadata.sorted_tables:
        table.create(op.get_bind(),checkfirst=True)

def downgrade():
    Run.__table__.drop(op.get_bind())
    Revision.__table__.drop(op.get_bind())
