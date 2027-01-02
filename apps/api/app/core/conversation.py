"""One thread per existing project. Accepted designs live only in project_snapshots."""
from typing import Literal
from sqlalchemy import Column, String, ForeignKey, JSON, Float, UniqueConstraint
from pydantic import Field
from app.models import Base, _uuid
from .contracts import Strict
from .assembly import Assembly


class Turn(Base):
    __tablename__ = "builder_turns"
    id = Column(String(36), primary_key=True, default=_uuid)
    project = Column(ForeignKey("projects.id"), nullable=False, index=True)
    owner = Column(ForeignKey("users.id"), nullable=False)
    key = Column(String(80), nullable=False)
    created = Column(Float, nullable=False)
    parent = Column(ForeignKey("project_snapshots.id"))
    revision = Column(ForeignKey("project_snapshots.id"))
    prompt = Column(String(2000), nullable=False)
    mode = Column(String(16), nullable=False)
    state = Column(String(24), nullable=False)
    content = Column(JSON, nullable=False)
    __table_args__ = (UniqueConstraint("owner","key"),)


class UserTurn(Strict):
    key: str = Field(min_length=1,max_length=80,pattern="^[a-zA-Z0-9_-]+$")
    text: str = Field(min_length=1,max_length=2000)
    mode: Literal["offline","gateway"]
    project: str | None = None
    parent: str | None = None
    draft: str = Field(default="",max_length=64)
    artifact: Literal["Schematic","Board","Bench","Mechanical","Simulation","Evidence"] = "Schematic"


class Decision(Strict):
    digest: str | None = None
    revised: Assembly | None = None
    choice: Literal["apply","cancel"]
    fields: list[str] | None = None
    draft: str = Field(default="",max_length=64)


from .synthesis import Requirements


class Operation(Strict):
    requirements: Requirements | None = None
    action: Literal["network","sensor","divider","enclosure","rc","edit","question","brief","run","export","compare","clarify","unsupported"]
    source: str = Field(min_length=1,max_length=2000)
    # A model can resolve free-form dimension requests to an explicit field.
    field: Literal["board.length","board.width","board.height","board.clearance",
                   "enclosure.length","enclosure.width","enclosure.height",
                   "enclosure.wall","enclosure.floor"] | None = None
    millimetres: float | None = None


class Plan(Strict):
    operations: list[Operation] = Field(min_length=1,max_length=8)


class Clarification(Strict):
    message: str


class ProposedChange(Strict):
    assembly: Assembly
    label: str


class Impact(Strict):
    changes: dict[str,list]
    affected: list[str]
    reuse: list[str]
    stale: list[str]
    warnings: list[str]


class Progress(Strict):
    name: str
    state: str
    job: str | None = None


class Result(Strict):
    message: str
    events: list[Progress]
    evidence: dict
