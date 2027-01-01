import time
from fastapi import APIRouter, Depends, HTTPException
from app.core.bench import Entry, Limits, Observation, compare
from app.core.snapshots import report
from app.models import EngineeringJob
from .core import scope
from .snapshots import find,head

router=APIRouter(prefix="/projects/{project_id}/snapshots/{sid}/bench")


def entries(ctx,sid):
    db,p=ctx
    find(ctx,sid)
    return db.query(Entry).filter_by(snapshot=sid,owner=p.owner_id).order_by(Entry.recorded)


@router.get("")
def history(sid:str,ctx=Depends(scope)):
    return [dict(id=r.id,recorded=r.recorded,**r.data) for r in entries(ctx,sid)]


@router.post("")
def record(sid:str,body:Limits|Observation,ctx=Depends(scope)):
    db,p=ctx
    snap=head(ctx,sid)
    if not snap or sid!=body.revision:
        raise HTTPException(409,"Choose the current revision")
    if isinstance(body,Limits):
        c=report(db,snap)["checks"].get("circuit",{})
        if c.get("state")!="completed" or c.get("numerical")!="passed":
            raise HTTPException(422,"Run a supported DC prediction first")
        output=db.get(EngineeringJob,c["job"]).outputs_json
        value=output.get("metrics",{}).get("output_V")
        if value is None:
            raise HTTPException(422,"Only DC output voltage is supported")
        data=body.model_dump()|dict(prediction_V=value,job=c["job"],node=output.get("output_net","OUT"))
    else:
        plan=entries(ctx,sid).filter_by(id=body.plan).first()
        if not plan or "prediction_V" not in plan.data:
            raise HTTPException(422,"Declare limits for this revision first")
        try:
            data=compare(plan.data,body,plan.recorded)
        except (ValueError,OverflowError,OSError):
            raise HTTPException(422,"Check revision, evidence type, calibration and observation time against the plan") from None
    if entries(ctx,sid).count()>=200:
        raise HTTPException(409,"Observation limit reached")
    row=Entry(snapshot=sid,owner=p.owner_id,recorded=time.time(),data=data)
    db.add(row)
    db.commit()
    return dict(id=row.id,**data)
