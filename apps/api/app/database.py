from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False,
)
if engine.dialect.name == "sqlite":
    from sqlalchemy import event

    @event.listens_for(engine,"connect")
    def foreign_keys(conn, record):
        conn.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from app import models  # noqa: F401
    from pathlib import Path
    from alembic.config import Config
    from alembic import command
    command.upgrade(Config(str(Path(__file__).resolve().parents[1]/"alembic.ini")), "head")
