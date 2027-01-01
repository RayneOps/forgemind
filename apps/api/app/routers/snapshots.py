"""Owner-scoped assembly edits and portable project evidence."""
import io
import json
import re
import time
from typing import Literal
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import Field, ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.assembly import Assembly, template, inspect, CATALOGUE, SCOPE
from app.core.contracts import REGISTRY
from app.core.dispatch import dispatch
from app.core.gateway import availability
from app.core.package import digest, metadata
from app.core.records import Run
from app.core.review import receipt, valid
from app.core.snapshots import Snapshot, changes, save, report
from app.models import EngineeringJob as Job
from .core import scope, require, download, Start, Text

router = APIRouter(prefix="/projects/{project_id}/snapshots")


class Patch(Start):
    assembly: Assembly
    parent: str | None
    approved: Literal[True]
    request: str = Field(default="",max_length=2000)
    issued: int = 0
    token: str = Field(default="",pattern="^[a-f0-9]{0,64}$")


class Selection(Start):
    only: Literal["circuit","enclosure"] | None = None


def history(ctx):
    db,p = ctx
    return db.query(Snapshot).filter_by(project=p.id).order_by(Snapshot.number.desc())


def find(ctx, sid):
    return require(history(ctx).filter_by(id=sid).first())


def head(ctx, parent):
    latest = history(ctx).first()
    if (latest.id if latest else None)!=parent:
        raise HTTPException(409,"Revision changed. Reload before applying edits.")
    return latest


@router.get("")
def index(ctx=Depends(scope)):
    rows = history(ctx).all()
    return dict(history=[dict(id=s.id,number=s.number) for s in rows],
        current=report(ctx[0],rows[0]) if rows else None,catalogue=CATALOGUE,
        templates={k:template(k) for k in ("sensor","divider","rc","blank")},gateway=availability())


@router.post("/board/preview")
def layout_preview(body:Assembly,auto:bool=False,ctx=Depends(scope)):
    from app.core.pcb import inspect_board
    try:
        return inspect_board(body,auto)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None


@router.post("/validate")
def validate(body: Assembly, ctx=Depends(scope)):
    return inspect(body)


def sign(p, body, assembly, issued):
    return receipt(p.id,p.owner_id,body.parent,body.parent,body.request,assembly,{},issued)


@router.post("/proposals")
def propose(body: Text, ctx=Depends(scope)):
    if body.mode!="offline":
        raise HTTPException(422,"Use the individual experiment editor for Gateway extraction.")
    current = head(ctx,body.parent)
    before = current.payload if current else {}
    data = Assembly.model_validate(before).model_dump()
    text = body.request.strip().lower().rstrip(".")
    length = re.fullmatch(r"change only the enclosure length to (\d+(?:\.\d+)?) mm",text)
    band = re.fullmatch(r"tighten the voltage range to (\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?) v",text)
    if length and data["enclosure"]:
        data["enclosure"]["length"] = float(length[1])
    elif band and data["target"]:
        lo,hi = map(float, band.groups())
        if lo < data["target"]["lower_V"] or hi > data["target"]["upper_V"]:
            raise HTTPException(422,"Specify a narrower interval within the existing range.")
        data["target"].update(lower_V=lo,upper_V=hi)
    elif text in ("use rc template","use divider template","use sensor template"):
        kind = text.split()[1]
        new = template(kind).model_dump()
        if kind!="sensor":
            new.update(board=data["board"],enclosure=data["enclosure"])
        data = new
    else:
        raise HTTPException(422,"Specify one existing target and exact units, or choose a supported template.")
    try:
        assembly = Assembly.model_validate(data)
    except ValidationError as error:
        raise HTTPException(422,error.errors()[0]["msg"]) from None
    issued = int(time.time())
    return dict(assembly=assembly,request=body.request,issued=issued,token=sign(ctx[1],body,assembly,issued),
                diff=changes(before,data),warning=SCOPE)


@router.patch("")
def apply(body: Patch, ctx=Depends(scope)):
    db,p = ctx
    existing = history(ctx).filter_by(key=body.key).first()
    if existing:
        if existing.payload!=body.assembly.model_dump() or existing.parent!=body.parent:
            raise HTTPException(409,"Edit key already used")
        return report(db,existing)
    head(ctx,body.parent)
    if body.request or body.token or body.issued:
        if not body.request or not valid(body.token,sign(p,body,body.assembly,body.issued),body.issued):
            raise HTTPException(409,"Edited or expired proposal. Review again.")
    try:
        source = "Accepted template" if "template" in body.request else "Accepted instruction" if body.request else "Accepted form"
        return report(db,save(db,p,history(ctx).all(),body.assembly,body.key,source))
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"Concurrent edit. Reload.") from None


@router.get("/{sid}")
def read(sid:str,ctx=Depends(scope)):
    return report(ctx[0],find(ctx,sid))


@router.get("/{sid}/compare/{other}")
def compare(sid:str,other:str,ctx=Depends(scope)):
    return changes(find(ctx,sid).payload,find(ctx,other).payload)


@router.post("/{sid}/runs",status_code=202)
def run(sid:str,body:Selection,tasks:BackgroundTasks,ctx=Depends(scope)):
    db,p = ctx
    snapshot = find(ctx,sid)
    head(ctx,sid)
    summary = report(db,snapshot)
    prefix = "assembly-"+digest((sid+body.key+str(body.only)).encode())
    previous = db.query(Run).filter_by(project=p.id).filter(Run.key.startswith(prefix)).all()
    if previous:
        return dict(jobs=[r.id for r in previous])
    jobs = []
    try:
        for name in summary["order"]:
            if name not in snapshot.bindings or body.only and name!=body.only:
                continue
            check = summary["checks"][name]
            if check["state"]=="stale":
                raise HTTPException(409,"Solver changed. Save a new revision.")
            if check["state"]=="completed" and not body.only:
                continue
            design = summary["designs"][name]
            op,domain,_ = REGISTRY[design["model_id"]]
            job = Job(owner_id=p.owner_id,project_id=p.id,operation=op,domain=domain,
                      inputs_json=design,status="waiting" if jobs else "queued")
            db.add(job)
            db.flush()
            db.add(Run(id=job.id,project=p.id,revision=check["revision"],key=prefix+"-"+name,
                       active=None if jobs else p.owner_id))
            jobs.append(job.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(429,"An experiment is already active.") from None
    if jobs:
        tasks.add_task(dispatch,jobs[0])
    return dict(jobs=jobs)


@router.post("/{sid}/drc")
def drc(sid:str,ctx=Depends(scope)):
    from app.core.kicad import check_board
    a=Assembly.model_validate(find(ctx,sid).payload)
    if not a.board:
        raise HTTPException(422,"Save a board first")
    return check_board(a)


@router.get("/{sid}/export")
def bundle(sid:str,ctx=Depends(scope)):
    summary = read(sid,ctx)
    def encode(data):
        return json.dumps(data,sort_keys=True,allow_nan=False,indent=2).encode()
    files = {"project.json":encode(summary),"parts.json":encode(summary["assembly"]["parts"]),
             "wiring.json":encode(summary["assembly"]["pins"]),"sources.json":encode(metadata("catalogue")),
             "catalogue.json":encode(CATALOGUE)}
    accepted=Assembly.model_validate(summary["assembly"])
    from app.core.handoff import materials,check_limits
    from .bench import history as observations
    files.update(materials(accepted))
    files["bench/observations.json"]=encode(observations(sid,ctx))
    files["system.json"]=encode(summary["system"])
    files["requirements.json"]=encode({"target":accepted.target.model_dump() if accepted.target else None,
        "board":summary["assembly"].get("board"),"thermal":summary["assembly"].get("thermal"),
        "dc_band":summary["assembly"].get("dc_band"),"assumptions":SCOPE,"origins":summary["origins"]})
    files["fit.json"]=encode(summary["checks"].get("fit",{"state":"unavailable"}))
    if accepted.board:
        from app.core.pcb import inspect_board
        from app.core.kicad import board_file
        files["board/layout.json"]=encode(inspect_board(accepted))
        files["board/review.kicad_pcb"]=board_file(accepted)
    for name,check in summary["checks"].items():
        for item in check.get("files",[]):
            ext = item["format"]
            files[name+"/experiment."+ext] = download(check["job"],ext,ctx).body
    from app.core.plots import approved,identity,plots
    fabrication="blocked · missing verified footprint register, routing, current checks or KiCad 9 DRC"
    if accepted.board and approved(accepted) and summary["system"]["state"]=="passed" and history(ctx).first().id==sid:
        from app.core.kicad import check_board
        if check_board(accepted)["state"]=="passed":
            try:
                files.update({"review-plots/"+name:body for name,body in plots(accepted).items()})
                fabrication="review only · front SMD, no drills, independent CAM review required"
            except ValueError:
                fabrication="blocked · unsupported plot geometry"
    expected=["board/layout.json","circuit/experiment.zip","enclosure/experiment.step","enclosure/experiment.stl"]
    files["manifest.json"] = encode(dict(schema_version="2.0",limitations=SCOPE,revision=sid,
        missing=[k for k in expected if k not in files],fabrication=fabrication,assembly_hash=identity(accepted),
        sha256={k:digest(v) for k,v in files.items()}))
    try:
        check_limits(files)
    except ValueError:
        raise HTTPException(413,"Package exceeds review limits") from None
    buf = io.BytesIO()
    with ZipFile(buf,"w",ZIP_DEFLATED) as archive:
        for name,data in files.items():
            archive.writestr(name,data)
    with ZipFile(buf) as archive:
        if archive.testzip() or any(archive.read(k)!=v for k,v in files.items()):
            raise HTTPException(500,"Archive verification failed")
    return Response(buf.getvalue(),media_type="application/zip",headers={
        "Cache-Control":"private, no-store","Content-Disposition":"attachment; filename=project.zip"})
