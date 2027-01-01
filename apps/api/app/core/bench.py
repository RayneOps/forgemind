"""Append-only observations. Bind a prediction and limits before accepting readings."""
from datetime import datetime, timezone
from typing import Literal, Annotated
from statistics import fmean
from sqlalchemy import Column, ForeignKey, JSON, String, Float
from pydantic import Field, model_validator
from app.models import Base,_uuid
from .contracts import Strict


class Entry(Base):
    __tablename__="bench_entries"
    id=Column(String(36),primary_key=True,default=_uuid)
    snapshot=Column(ForeignKey("project_snapshots.id"),nullable=False,index=True)
    owner=Column(ForeignKey("users.id"),nullable=False)
    recorded=Column(Float,nullable=False)
    data=Column(JSON,nullable=False)


class Limits(Strict):
    revision: str
    kind: Literal["synthetic","physical"]
    unit: Literal["V"]
    low: float
    high: float

    @model_validator(mode="after")
    def interval(self):
        if not -10000<=self.low<self.high<=10000:
            raise ValueError("Invalid DC acceptance interval")
        return self


Label=Annotated[str,Field(min_length=1,max_length=160,pattern=r"\S")]


class Observation(Strict):
    revision: str
    plan: str
    kind: Literal["synthetic","physical"]
    unit: Literal["V"]
    instrument: Label
    calibration: Literal["current","expired","unknown","synthetic"]
    conditions: Label
    uncertainty: float=Field(ge=0,le=10000)
    operator: Label
    time: Label
    readings: list[Annotated[float,Field(ge=-10000,le=10000)]]=Field(min_length=1,max_length=128)


def compare(plan: dict, record: Observation, created: float) -> dict:
    if any(plan[k]!=getattr(record,k) for k in ("revision","kind","unit")):
        raise ValueError("Plan and observation mismatch")
    when=datetime.fromisoformat(record.time)
    if not when.tzinfo or not created<=when.timestamp()<=datetime.now(timezone.utc).timestamp():
        raise ValueError("Use a timezone-aware observation time after declaring limits")
    if record.kind=="physical" and record.calibration=="synthetic":
        raise ValueError("Invalid physical calibration")
    mean=fmean(record.readings)
    margin=min(min(record.readings)-plan["low"],plan["high"]-max(record.readings))-record.uncertainty
    state="outside" if margin<0 else "within"
    if record.kind=="physical" and record.calibration!="current":
        state="inconclusive"
    return record.model_dump() | dict(mean_V=mean,delta_V=mean-plan["prediction_V"],margin_V=margin,state=state,
        explanation="Signed mean minus prediction. Margin covers every reading plus absolute uncertainty. Check source, load and calibration.")
