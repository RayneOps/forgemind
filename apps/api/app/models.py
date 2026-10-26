import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    String, Text, Boolean, DateTime, Integer, Float,
    ForeignKey, JSON, Enum as SAEnum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

def _uuid() -> str:
    return str(uuid.uuid4())

def _now() -> datetime:
    return datetime.now(timezone.utc)


# ─── Identity ────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    projects: Mapped[list["Project"]] = relationship("Project", back_populates="owner")
    engineering_jobs: Mapped[list["EngineeringJob"]] = relationship("EngineeringJob", back_populates="owner")


# ─── Projects ─────────────────────────────────────────────────────────────────

class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    domain: Mapped[Optional[str]] = mapped_column(String(100))  # primary domain
    status: Mapped[str] = mapped_column(String(50), default="active")
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)  # requirements, constraints, etc.
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    owner: Mapped[User] = relationship("User", back_populates="projects")
    artifacts: Mapped[list["Artifact"]] = relationship("Artifact", back_populates="project")
    engineering_jobs: Mapped[list["EngineeringJob"]] = relationship("EngineeringJob", back_populates="project")
    agent_tasks: Mapped[list["AgentTask"]] = relationship("AgentTask", back_populates="project")
    requirements: Mapped[list["ProjectRequirement"]] = relationship("ProjectRequirement", back_populates="project")


class ProjectRequirement(Base):
    __tablename__ = "project_requirements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    req_type: Mapped[str] = mapped_column(String(50))  # functional, constraint, assumption
    text: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(30), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    project: Mapped[Project] = relationship("Project", back_populates="requirements")


# ─── Artifacts ────────────────────────────────────────────────────────────────

class Artifact(Base):
    __tablename__ = "artifacts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(100))  # cad_model, schematic, firmware, simulation_result, bom, report
    domain: Mapped[str] = mapped_column(String(100))
    version: Mapped[int] = mapped_column(Integer, default=1)
    file_path: Mapped[Optional[str]] = mapped_column(String(1024))
    content_json: Mapped[Optional[dict]] = mapped_column(JSON)  # structured content (parameters, calculations, etc.)
    verification_state: Mapped[str] = mapped_column(String(50), default="conceptual")
    # States: conceptual, calculated, geometry_validated, compilation_verified, simulation_completed, simulation_reviewed
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    project: Mapped[Project] = relationship("Project", back_populates="artifacts")


# ─── Engineering Jobs ─────────────────────────────────────────────────────────

class EngineeringJob(Base):
    __tablename__ = "engineering_jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    operation: Mapped[str] = mapped_column(String(100))  # e.g. control_analysis, firmware_compile, cad_generate
    domain: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(50), default="queued")
    # statuses: queued, running, completed, failed, cancelled, awaiting_approval
    inputs_json: Mapped[Optional[dict]] = mapped_column(JSON)
    outputs_json: Mapped[Optional[dict]] = mapped_column(JSON)
    logs: Mapped[Optional[str]] = mapped_column(Text)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    artifact_id: Mapped[Optional[str]] = mapped_column(ForeignKey("artifacts.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    owner: Mapped[User] = relationship("User", back_populates="engineering_jobs")
    project: Mapped[Project] = relationship("Project", back_populates="engineering_jobs")


# ─── Agent Tasks ──────────────────────────────────────────────────────────────

class AgentTask(Base):
    __tablename__ = "agent_tasks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    parent_task_id: Mapped[Optional[str]] = mapped_column(ForeignKey("agent_tasks.id"))
    agent_type: Mapped[str] = mapped_column(String(100))  # coordinator, mechanical, electronics, firmware, etc.
    task_description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    inputs_json: Mapped[Optional[dict]] = mapped_column(JSON)
    outputs_json: Mapped[Optional[dict]] = mapped_column(JSON)
    reasoning: Mapped[Optional[str]] = mapped_column(Text)
    tool_calls_json: Mapped[Optional[list]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    project: Mapped[Project] = relationship("Project", back_populates="agent_tasks")
    children: Mapped[list["AgentTask"]] = relationship("AgentTask", foreign_keys=[parent_task_id])


# ─── BOM ──────────────────────────────────────────────────────────────────────

class BillOfMaterials(Base):
    __tablename__ = "bills_of_materials"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(100))
    items_json: Mapped[Optional[list]] = mapped_column(JSON)  # list of BOM items
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
