from alembic import context
from app.database import engine
from app.core import records
with engine.begin() as connection:
    context.configure(connection=connection)
    context.run_migrations()
