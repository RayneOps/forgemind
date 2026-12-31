"""Revision identity and dispatch constraints extend the existing engineering jobs."""
from sqlalchemy import Column,String,JSON,ForeignKey,UniqueConstraint,Integer,Float
from app.models import Base,_uuid

class Revision(Base):
    __tablename__="design_revisions"
    id=Column(String(36),primary_key=True,default=_uuid)
    project_id=Column(ForeignKey("projects.id"),nullable=False)
    parent=Column(ForeignKey("design_revisions.id"))
    creator=Column(ForeignKey("users.id"),nullable=False)
    frozen=Column(JSON,nullable=False)
    created=Column(Float,nullable=False)

class Run(Base):
    __tablename__="core_runs"
    id=Column(ForeignKey("engineering_jobs.id"),primary_key=True)
    revision=Column(ForeignKey("design_revisions.id"),nullable=False)
    project=Column(ForeignKey("projects.id"),nullable=False)
    active=Column(ForeignKey("users.id"),unique=True)
    key=Column(String(100),nullable=False)
    attempts=Column(Integer,default=0)
    heartbeat=Column(Float)
    manifest=Column(JSON)
    __table_args__=(UniqueConstraint("project","key"),)
