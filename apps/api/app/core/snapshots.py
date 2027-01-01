"""Immutable assembly history. Bind physics, not presentation, to Core revisions."""
import json
import os
import time
from importlib.metadata import version

from sqlalchemy import Column, ForeignKey, Integer, JSON, String, UniqueConstraint
from app.models import Base, EngineeringJob as Job, _uuid, _now
from .assembly import Assembly, inspect, fit
from .contracts import Charge
from .package import digest
from .records import Revision, Run


class Snapshot(Base):
    __tablename__ = "project_snapshots"
    id = Column(String(36), primary_key=True, default=_uuid)
    project = Column(ForeignKey("projects.id"), nullable=False)
    parent = Column(ForeignKey("project_snapshots.id"))
    number = Column(Integer, nullable=False)
    key = Column(String(100), nullable=False)
    payload = Column(JSON, nullable=False)
    origins = Column(JSON, nullable=False)
    bindings = Column(JSON, nullable=False)
    __table_args__ = (UniqueConstraint("project","number"), UniqueConstraint("project","key"))


def fields(data, prefix=""):
    result = {}
    for key, value in data.items():
        name = prefix + key
        if isinstance(value, dict):
            result.update(fields(value, name+"."))
        elif key in ("parts", "pins"):
            for item in value:
                result.update(fields(item, name+"."+item.get("ref", item.get("pin"))+"."))
        else:
            result[name] = value
    return result


def changes(before, after):
    a,b = fields(before), fields(after)
    return {k:[a.get(k), b.get(k)] for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}


def signature(design):
    model = design["model_id"]
    cad = model == "enclosure.v1"
    packages = ("build123d","cadquery-ocp-novtk") if cad else ("numpy","scipy")
    solver = os.getenv("CORE_RC_SOLVER","rc_batch.v1") if model=="rc_charge.v1" else model
    if model=="linear.v1":
        solver="linear.v1/expm.1"
    provenance = [solver, "workspace.v1", [version(p) for p in packages]]
    return digest(json.dumps([design,provenance], sort_keys=True).encode())


def latest(db, project, rid):
    return db.query(Job).join(Run, Run.id==Job.id).filter(
        Run.project==project, Run.revision==rid, Job.project_id==project
    ).order_by(Job.created_at.desc()).first()


def physics(d):
    return {k:v for k,v in d.items() if k not in ("lower_V","upper_V")}


def reassess(db, job, source):
    """Use only same-owner recorded samples at the exact original measurement time."""
    from .charge import assess, parameters, rank, SETTINGS
    previous = db.query(Job).filter_by(id=source, owner_id=job.owner_id,
        project_id=job.project_id,status="completed").one()
    data = previous.outputs_json
    d = Charge.model_validate(job.inputs_json)
    if (physics(previous.inputs_json)!=physics(job.inputs_json) or
        data["solver_version"]!=os.getenv("CORE_RC_SOLVER","rc_batch.v1") or
        data["settings_version"]!=SETTINGS):
        raise ValueError("Trace provenance mismatch")
    cases = []
    for k in d.R:
        for i, corner in enumerate([(0,0),(-1,-1),(-1,1),(1,-1),(1,1)]):
            row = data["cases"][len(cases)]
            if row["kOhm"]!=k or tuple(row["corner"])!=corner or len(row["trace"])!=121:
                raise ValueError("Invalid trace")
            cases.append(assess(d,parameters(d,k,i,*corner),row["V"],row["refined_V"],row["trace"]))
    return rank(d,cases,data["solver_version"]) | dict(trace_source=source,stages={"evaluate":"completed"})


def save(db, project, history, assembly, key, source, *, commit=True):
    parent = history[0] if history else None
    payload = assembly.model_dump()
    if assembly.layout and assembly.board:
        from .pcb import derive
        payload["layout"]=derive(assembly).model_dump()
    diff = changes(parent.payload if parent else {}, payload)
    number = parent.number+1 if parent else 1
    origins = {k:(f"{source} · r{number}" if k in diff or not parent else parent.origins.get(k,source))
               for k in fields(payload)}
    bindings = {}
    for name, design in inspect(assembly)["designs"].items():
        fingerprint = signature(design)
        prior = [s.bindings[name] for s in history if name in s.bindings]
        match = next((b for b in prior if b["signature"]==fingerprint),None)
        if match:
            bindings[name] = match
            continue
        frozen = dict(schema_version="1.0",request="Accepted project assembly",mode="offline",
                      design=design, origins=origins, assumptions="Synthetic ideal models only",catalogue="0.1.0")
        if design["model_id"]=="rc_charge.v1":
            for b in prior:
                if b.get("physics")==signature(physics(design)):
                    previous = latest(db,project.id,b["revision"])
                    if previous and previous.status=="completed":
                        frozen["trace_source"] = previous.id
                        break
        rev = Revision(project_id=project.id,creator=project.owner_id,created=time.time(),
                       parent=prior[0]["revision"] if prior else None,frozen=frozen)
        db.add(rev)
        db.flush()
        bindings[name] = dict(signature=fingerprint,physics=signature(physics(design)),revision=rev.id)
    snapshot = Snapshot(project=project.id,parent=parent.id if parent else None,number=number,
                        payload=payload,origins=origins,bindings=bindings,key=key)
    project.updated_at = _now()
    db.add(snapshot)
    if commit:
        db.commit()
    else:
        db.flush()
    return snapshot


def report(db, snapshot):
    a = Assembly.model_validate(snapshot.payload)
    graph = inspect(a)
    checks = {}
    for name, binding in snapshot.bindings.items():
        j = latest(db,snapshot.project,binding["revision"])
        current = binding["signature"]==signature(graph["designs"][name])
        data = (j.outputs_json or {}) if j and current else {}
        checks[name] = dict(revision=binding["revision"],job=j.id if j and current else None,
            state=("stale" if not current else j.status if j else "never run"),
            verdict=data.get("verdict"), numerical=data.get("numerical"),selected=data.get("selected"),
            logs=j.logs if j and current else None,files=data.get("files",[]))
    if a.board:
        cad = checks["enclosure"]
        if cad["state"]=="completed":
            geometry = db.get(Job,cad["job"]).outputs_json["checks"]
            checks["fit"] = dict(state="completed",**fit(a.board,geometry["cavity_mm"]))
        else:
            checks["fit"] = dict(state="blocked")
    for name,error in graph["errors"].items():
        checks[name] = dict(state="unsupported", logs=error)
    from .system import evaluate
    circuit=checks.get("circuit",{})
    output=db.get(Job,circuit["job"]).outputs_json if circuit.get("job") and circuit["state"]=="completed" else {}
    return dict(system=evaluate(a,checks,output),id=snapshot.id,number=snapshot.number,parent=snapshot.parent,assembly=snapshot.payload,
                origins=snapshot.origins,checks=checks,**graph)
