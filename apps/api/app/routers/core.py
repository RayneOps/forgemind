"""Project ownership is resolved before every nested lookup."""
import time
from typing import Literal
from app.core.gateway import Gateway, GatewayError, availability
from app.core.proposal import Draft, extract, corroborate
from app.core.provenance import verify, DEFAULTS
from app.core.review import receipt, valid
from fastapi import APIRouter,Depends,HTTPException,BackgroundTasks,Response,Query
from sqlalchemy.exc import IntegrityError
from pydantic import Field
from app.auth import get_current_user
from app.database import get_db
from app.models import EngineeringJob as Job,Artifact
from app.core.contracts import Strict,Design,REGISTRY,PRESETS
from app.core.records import Revision,Run
from app.core.dispatch import dispatch
from app.core.storage import store
from app.core.package import metadata
from .engineering import _check_project

router=APIRouter(prefix="/projects/{project_id}/core")

def scope(project_id:str,db=Depends(get_db),user=Depends(get_current_user)):
    return db,_check_project(db,project_id,user.id)

def require(value):
    if value is None:
        raise HTTPException(404,"Resource unavailable")
    return value

def revision(ctx,rid):
    db,p=ctx
    return require(db.query(Revision).filter_by(project_id=p.id,id=rid).first())

def job(ctx,rid):
    db,p=ctx
    return require(db.query(Job).join(Run,Run.id==Job.id).filter(Job.id==rid,Job.owner_id==p.owner_id,
        Job.project_id==p.id,Run.project==p.id).first())

class Text(Strict):
    request:str=Field(min_length=1,max_length=2000)

    mode: Literal["offline","gateway"] = "offline"
    parent: str | None = Field(default=None,max_length=36)


class Proposal(Text):
    reviewed: Design | None = None


class Freeze(Text):
    design:Design
    approved: bool = False
    token: str = Field(default="",max_length=64,pattern="^[a-f0-9]*$")
    issued: int = 0
    spans: dict[str,str] = Field(default_factory=dict,max_length=20)

class Start(Strict):
    key:str=Field(min_length=1,max_length=100,pattern=r"^[a-zA-Z0-9_-]+$")

EXAMPLES=["Create an open-top enclosure for a classroom sensor project. Outer dimensions 80 × 50 × 30 mm. Use 2 mm walls and a 2 mm floor. Export STEP and STL.",
"Design a charging circuit with a 5 V ideal step, a 10 µF capacitor initially at 0 V, and one resistor from 10, 12, 15 or 18 kΩ. The capacitor must reach 3.00–3.30 V at 150 ms, including ±1% resistance and ±5% capacitance variation. Simulate for 600 ms and explain the selection.",
"Find the unloaded divider output for a 5 V supply with 10 kΩ above and 10 kΩ below the tap.",
"Release a 1 kg mass from 1 m at rest with a 4 N/m spring and 4 N·s/m damping. Simulate 1 s.",
"Release a 1 m ideal pendulum at 30 degrees from rest with gravity 9.81 m/s². Measure its period."]

@router.get("/models")
def models(ctx=Depends(scope)):
    return dict(development=metadata("development"),gateway=availability(),presets=PRESETS,examples=EXAMPLES,card=metadata("card"),sources=metadata("catalogue"),
                bounds=[type(d).model_json_schema() for d in PRESETS])

def normalize(s):
    return " ".join(s.replace("μF","uF").replace("µF","uF").replace("kΩ","kOhm").replace("–","-").split())

def head(ctx, design: Design) -> str | None:
    db,project = ctx
    query = db.query(Revision).filter_by(project_id=project.id).order_by(Revision.created.desc())
    return next((r.id for r in query if r.frozen["design"]["model_id"]==design.model_id),None)


def sign(ctx, body: Text, design: Design, spans: dict, issued: int) -> str:
    _, project = ctx
    return receipt(project.id,project.owner_id,body.parent,head(ctx,design),body.request,design,spans,issued)


@router.post("/proposals")
def propose(body:Proposal,ctx=Depends(scope)):
    parent = revision(ctx,body.parent) if body.parent else None
    if body.mode=="gateway":
        provider = Gateway()
        try:
            draft = (corroborate(body.request,body.reviewed,provider) if body.reviewed
                     else extract(body.request,provider))
        except GatewayError as exc:
            raise HTTPException(exc.status,str(exc),headers={"X-Request-ID":provider.request_id}) from None
        if not isinstance(draft,Draft):
            return draft
        if parent and parent.frozen["design"]["model_id"]!=draft.design.model_id:
            raise HTTPException(409,"Switch model before requesting a revision.")
        issued = int(time.time())
        return draft.model_dump() | dict(issued=issued,request_id=provider.request_id,
            conversions=verify(body.request,draft.design,draft.spans),
            defaults=sorted(DEFAULTS & draft.design.model_dump().keys()),
            token=sign(ctx,body,draft.design,draft.spans,issued))
    for text,d in zip(EXAMPLES,PRESETS):
        if normalize(text)==normalize(body.request):
            return dict(status="draft",design=d,origins={k:"user" for k in d.model_dump()},missing=[])
    return dict(status="unsupported",missing=["design"],reason="Offline parser accepts the listed examples. Review every form field.")

@router.post("/revisions")
def freeze(body:Freeze,ctx=Depends(scope)):
    db,p=ctx
    if body.parent and revision(ctx,body.parent).frozen["design"]["model_id"]!=body.design.model_id:
        raise HTTPException(409,"Parent model mismatch")
    data=body.model_dump(exclude={"token","issued","approved","spans"})
    if body.mode=="gateway":
        if not body.approved or not valid(body.token,sign(ctx,body,body.design,body.spans,body.issued),body.issued):
            raise HTTPException(409,"Review required. The draft changed, expired or was superseded.")
        data["conversions"]=verify(body.request,body.design,body.spans)
        data["spans"]=body.spans
    elif body.token or body.spans:
        raise HTTPException(409,"Discard the gateway draft before switching mode.")
    data.update(schema_version="1.0",catalogue="0.1.0",origins={k:"user:accepted form" for k in data["design"]},
        assumptions=metadata("card")["limits"] if body.design.model_id=="rc_charge.v1" else "Sharp corners, no holes, millimetres")
    card=metadata("development").get(body.design.model_id)
    if card:
        data.update(assumptions=card["limits"],review=card["review"],card_version=card["version"])
    if body.mode=="gateway":
        data["origins"]={key:"catalogue default" if key in DEFAULTS else "reviewed request"
                         for key in data["design"]}
    r=Revision(project_id=p.id,creator=p.owner_id,parent=body.parent,created=time.time(),frozen=data)
    db.add(r)
    db.commit()
    return dict(id=r.id)

def describe(db,r):
    return r.frozen|dict(id=r.id,created=r.created,runs=[x.id for x in db.query(Run).filter_by(revision=r.id,project=r.project_id)])

@router.get("/revisions")
def history(ctx=Depends(scope)):
    db,p=ctx
    return [describe(db,r) for r in db.query(Revision).filter_by(project_id=p.id).order_by(Revision.created.desc())]

@router.get("/revisions/{rid}")
def read(rid:str,ctx=Depends(scope)):
    return describe(ctx[0],revision(ctx,rid))

@router.post("/revisions/{rid}/runs",status_code=202)
def enqueue(rid:str,body:Start,tasks:BackgroundTasks,ctx=Depends(scope)):
    db,p=ctx
    d=revision(ctx,rid).frozen["design"]
    op,domain,_=REGISTRY[d["model_id"]]
    j=Job(owner_id=p.owner_id,project_id=p.id,operation=op,domain=domain,inputs_json=d)
    db.add(j)
    db.flush()
    db.add(Run(id=j.id,project=p.id,revision=rid,key=body.key,active=p.owner_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        run=db.query(Run).filter_by(project=p.id,key=body.key).first()
        if not run:
            raise HTTPException(429,"One active job allowed. Wait or cancel.")
        if run.revision!=rid:
            raise HTTPException(409,"Use a new key for another revision")
        j=job(ctx,run.id)
    if j.status=="queued":
        tasks.add_task(dispatch,j.id)
    return dict(id=j.id,job_id=j.id)

@router.get("/runs/{rid}")
def status(rid:str,ctx=Depends(scope)):
    j=job(ctx,rid)
    r=ctx[0].get(Run,rid)
    data=j.outputs_json or {}
    return dict(id=rid,status=j.status,revision=r.revision,attempts=r.attempts,manifest=r.manifest,
        logs=j.logs,physical="no physical evidence",count=len(data.get("cases",[])),
        numerical="inconclusive" if j.status in ("failed","cancelled") else data.get("numerical","unchecked"),
        verdict=data.get("verdict","not evaluated"),**{k:v for k,v in data.items() if k not in ("numerical","verdict","cases")})

@router.get("/runs/{rid}/evidence")
def evidence(rid:str,offset:int=Query(0,ge=0),limit:int=Query(160,ge=1,le=160),ctx=Depends(scope)):
    data=job(ctx,rid).outputs_json or {}
    return dict(checks=data.get("checks"),cases=data.get("cases",[])[offset:offset+limit])

@router.post("/runs/{rid}/cancel")
def cancel(rid:str,ctx=Depends(scope)):
    db,p=ctx
    j=job(ctx,rid)
    if db.query(Job).filter(Job.id==j.id,Job.status.in_(["queued","waiting"])).update(dict(status="cancelled")):
        db.get(Run,rid).active=None
    else:
        db.query(Job).filter_by(id=j.id,status="running").update(dict(status="cancelled"))
    db.commit()
    return status(rid,ctx)

@router.get("/runs/{rid}/export")
def download(rid:str,format:str="zip",ctx=Depends(scope)):
    db,p=ctx
    files=(job(ctx,rid).outputs_json or {}).get("files",[])
    entry=require(next((f for f in files if f["format"]==format),None))
    a=require(db.query(Artifact).filter_by(id=entry["id"],project_id=p.id,is_deleted=False).first())
    try:
        return Response(store.read(a),media_type=entry["mime"],headers={"Content-Disposition":"attachment; filename="+a.name,"Cache-Control":"private, no-store"})
    except (ValueError,OSError):
        raise HTTPException(404,"Missing or damaged file. Run again.")
