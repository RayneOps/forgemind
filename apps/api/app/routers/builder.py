"""Conversation orchestration. Keep the snapshot and all job claims in one transaction."""
import time
import os
from app.core.inference import ALIAS, infer, digest
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError
from pydantic import ValidationError
from app.auth import get_current_user
from app.database import get_db
from app.models import Project, ProjectRequirement, _now
from app.core.assembly import Assembly, SCOPE, inspect
from app.core.conversation import Turn, UserTurn, Decision, Progress, Result
from app.core.planning import coordinate, propose, impact, subset, SOLAR, clarification, continuation
from app.core.snapshots import report, save, changes
from app.core.gateway import GatewayError
from app.core.builder_status import diagnostic, verified
from .core import scope, require, job
from .engineering import _check_project
from .snapshots import history, find, head, run, Selection

router = APIRouter()
path = "/projects/{project_id}/conversation"


@router.get("/builder/status")
def status(probe: bool=False, user=Depends(get_current_user)):
    return diagnostic(probe)


def conversation(ctx):
    db,p = ctx
    return db.query(Turn).filter_by(project=p.id,owner=p.owner_id)


def describe(a: Assembly) -> str:
    facts = []
    if a.enclosure:
        e = a.enclosure
        facts.append(f"Shell {e.length:g} × {e.width:g} × {e.height:g} mm, walls {e.wall:g} mm, floor {e.floor:g} mm.")
    if a.board:
        b = a.board
        facts.append(f"Board {b.length:g} × {b.width:g} × {b.height:g} mm, minimum lateral gap {b.clearance:g} mm.")
    for part in a.parts:
        unit = {"source":"V","resistor":"kΩ","load":"kΩ","capacitor":"µF"}.get(part.kind)
        if unit:
            facts.append(f"{part.ref} · {', '.join(f'{v:g}' for v in part.values)} {unit} ±{part.tolerance*100:g}%.")
    if a.thermal:
        facts.append(f"Ambient {a.thermal.ambient_C} °C, resistance {a.thermal.resistance_K_W} K/W, maximum {a.thermal.limit_C} °C.")
    if a.target:
        t = a.target
        facts.append(f"From {t.initial_V:g} V to {t.lower_V:g}–{t.upper_V:g} V at {t.at_ms:g} ms over {t.duration_ms:g} ms.")
    return " ".join(facts) or "No saved assembly yet."


def evidence(ctx,sid):
    snap = report(ctx[0],find(ctx,sid))
    events, details, lines = [], {}, []
    for name,item in snap["checks"].items():
        events.append(Progress(name=name,state=item["state"],job=item.get("job")))
        if item["state"]!="completed":
            if item["state"]=="failed":
                category=(item.get("logs") or "").split(" · ")[0]
                reason={"TimeoutError":"Native worker time limit reached. Retry when resources are available.",
                        "MemoryError":"Native worker memory limit reached. Simplify the design.",
                        "WorkerFailure":"Worker validation failed. Check the input graph and installed tools."}
                lines.append(name+" failed. "+reason.get(category,"Open Evidence to inspect the worker and retry."))
            continue
        if name=="fit":
            x,y,z = item["clearance_mm"]
            lines.append(f"Fit {item['verdict']} · {x:g} mm per end, {y:g} mm per side, {z:g} mm above.")
            if item["verdict"]=="fail":
                lines.append("Increase enclosure dimensions or reduce the board. Review a change before applying it.")
        else:
            output = job(ctx,item["job"]).outputs_json
            if name=="enclosure":
                volume = output["checks"]["volume_mm3"]
                lines.append(f"Verified shell volume {volume:,.6f}".rstrip("0").rstrip(".")+" mm³.")
            elif output.get("cases"):
                selected = output.get("selected")
                if selected is not None:
                    lines.append(f"Selected {selected:g} kΩ · best worst-case voltage margin.")
                elif output["verdict"]=="fail":
                    lines.append("No candidate keeps all tolerance corners inside the requested voltage band.")
                    nearest = output.get("closest")
                    values = [r["V"] for r in output["cases"] if r["kOhm"]==nearest]
                    if values:
                        lines.append(f"Closest {nearest:g} kΩ spans {min(values):.4f}–{max(values):.4f} V at the measurement time.")
                else:
                    lines.append("The electrical check is inconclusive.")
                cases = output["cases"]
                shown = selected if selected is not None else output.get("closest")
                trace = next((c for c in cases if not c["case"] and c["kOhm"]==shown),cases[0])
                details.update(trace=trace["trace"],resistance=trace["kOhm"],count=len(cases))
            elif output.get("nodes_V"):
                lines.append(f"{output['output_net']} = {output['metrics']['output_V']:.8g} V · DC loss {output['metrics']['loss_W']:.6g} W. Nominal ideal model.")
            elif output.get("metrics"):
                lines.append(f"Unloaded divider output {output['metrics']['output_V']:.5g} V.")
    system=snap["system"]
    if snap["assembly"].get("thermal"):
        lines.append(next(row["detail"] for row in system["rows"] if row["name"]=="thermal"))
    if snap["assembly"].get("dc_band"):
        row=next(r for r in system["rows"] if r["name"]=="DC output")
        lines.append(row["detail"]+" · "+row["state"])
    if snap["assembly"].get("layout"):
        lines.append("System checks · "+system["state"]+". See Evidence for routing and fit.")
    return Result(message=" ".join(lines),events=events,evidence=details)


@router.get(path)
def thread(ctx=Depends(scope)):
    current = history(ctx).first()
    turns = conversation(ctx).order_by(Turn.created).all()
    return dict(parent=current.id if current else None, number=current.number if current else 0,
        turns=[dict(id=t.id,key=t.key,text=t.prompt,mode=t.mode,state=t.state,revision=t.revision,
                    parent=t.parent,candidate=t.content.get("assembly") if t.content.get("digest") else None,**{k:v for k,v in t.content.items() if k not in ("plan","assembly","pending")})
               for t in turns])


@router.get(path+"/results/{sid}")
def results(sid:str,ctx=Depends(scope)):
    return evidence(ctx,sid)


def execute(ctx,turn,assembly,tasks):
    db,p = ctx
    if assembly is not None:
        snapshot = save(db,p,history(ctx).all(),assembly,turn.id,"Accepted "+turn.mode+" request",commit=False)
        turn.revision = snapshot.id
    else:
        turn.revision = turn.parent
    turn.state = "accepted"
    turn.content = {k:v for k,v in turn.content.items() if k!="assembly"} | dict(
        message="Using the saved assembly. Only affected checks are queued. "+SCOPE)
    db.flush()
    # Reuse the existing concurrency guard, dispatch, artifact store and recovery.
    batch = run(turn.revision,Selection(key=turn.id),tasks,ctx)
    turn.content = turn.content | dict(jobs=batch["jobs"])
    db.commit()


def existing(db,owner,body):
    row = db.query(Turn).filter_by(owner=owner,key=body.key).first()
    if row:
        _check_project(db,row.project,owner)
        if (row.prompt!=body.text or row.mode!=body.mode or row.parent!=body.parent or
            body.project and row.project!=body.project):
            raise HTTPException(409,"This send key already belongs to another turn.")
        return dict(project=row.project,id=row.id)


@router.post("/builder/turns")
async def submit(body: UserTurn, tasks: BackgroundTasks, request: Request,
                 db=Depends(get_db),user=Depends(get_current_user)):
    if not body.text.strip():
        raise HTTPException(422,"Describe what you want to build.")
    duplicate = existing(db,user.id,body)
    if duplicate:
        return duplicate
    p = _check_project(db,body.project,user.id) if body.project else None
    if not p and body.parent:
        raise HTTPException(409,"Missing project.")
    current = head((db,p),body.parent) if p else None
    base = Assembly.model_validate(current.payload) if current else Assembly()
    facts = describe(base)
    previous = conversation((db,p)).order_by(Turn.created.desc()).first() if p else None
    prompt = body.text
    if previous and previous.state=="clarification" and previous.parent==body.parent:
        prompt = continuation(previous.content.get("pending",previous.prompt),body.text)
    engineer=body.mode=="gateway" and os.getenv("RAYNEOPS_AI_CHAT_MODEL")==ALIAS
    if engineer and previous and previous.state=="clarification" and previous.parent==body.parent:
        prompt=previous.content.get("pending",previous.prompt)+"\n"+body.text
    if body.mode=="gateway":
        db.rollback()
    if body.mode=="gateway" and not engineer and not (await run_in_threadpool(diagnostic,True))["alias"]:
        raise HTTPException(503,"Gateway unavailable or model permission missing. Retry or explicitly choose Offline.")
    try:
        if engineer:
            plan,candidate,metrics=await infer(prompt,base,body,request)
            op=plan.kind
        else:
            plan = await run_in_threadpool(coordinate,prompt,body.mode,
                dict(accepted=facts,artifact=body.artifact,revision=body.parent))
            op=plan.operations[0].action
    except GatewayError as exc:
        raise HTTPException(exc.status,str(exc)) from None
    except ValueError:
        raise HTTPException(422,"Use up to eight complete instructions with valid units, ordered bounds and catalogue ranges.") from None
    if await request.is_disconnected():
        raise HTTPException(499,"Request cancelled.")
    if body.mode=="gateway":
        verified()
    try:
        if p:
            db.expire_all()
            p = _check_project(db,body.project,user.id)
            head((db,p),body.parent)
        else:
            titles = {"network":"Passive network","sensor":"Classroom sensor","enclosure":"Open-top enclosure",
                      "divider":"Unloaded divider","rc":"RC input circuit","brief":"Solar power conversion"}
            title = " ".join(body.text.split()[:7])[:60].rstrip(" .,")
            p = Project(owner_id=user.id,title=titles.get(op,title))
            db.add(p)
            db.flush()
        ctx = (db,p)
        turn = Turn(owner=user.id,project=p.id,key=body.key,created=time.time(),mode=body.mode,
                    prompt=body.text,parent=body.parent,state="answer",content={})
        p.updated_at = _now()
        db.add(turn)
        db.flush()
        content = dict(plan=plan.model_dump(),draft=body.draft,artifact=body.artifact)
        immediate = None
        if engineer:
            content.update(metrics=metrics,assumptions=plan.assumptions,rationale=plan.rationale)
        if engineer and candidate is not None:
            preview=impact(base,candidate,report(db,current)["checks"] if current else {})
            if not preview.changes:
                raise HTTPException(422,"Already matches the saved design.")
            turn.state="review"
            content.update(assembly=candidate.model_dump(),impact=preview.model_dump(),
                digest=digest(user.id,p.id,body.parent,candidate),
                checks=[s.name for s in plan.operations if s.action=="check"],
                partial=all(s.action in ("set","change","size","resize","value") for s in plan.operations),
                message="Review the proposed assembly. "+describe(candidate))
        elif op=="brief":
            content.update(message=SOLAR)
            if not db.query(ProjectRequirement).filter_by(project_id=p.id,text=SOLAR).first():
                db.add(ProjectRequirement(project_id=p.id,req_type="functional",text=SOLAR,priority="high"))
        elif op=="clarify":
            turn.state="clarification"
            if engineer:
                content.update(message=" ".join(plan.missing),pending=prompt)
            else:
                content.update(clarification(prompt,bool(current)).model_dump(),pending=prompt)
        elif op=="unsupported":
            content.update(message="I can build open-top enclosures, a classroom sensor, series RC and passive networks. This operation is unavailable.")
        elif op in ("question","export","compare","run"):
            turn.revision = body.parent
            content.update(message="Saved revision · "+facts)
            if op=="compare" and current and current.parent:
                content.update(comparison=changes(find(ctx,current.parent).payload,current.payload))
            if op=="run" and current:
                turn.content=content
                execute(ctx,turn,None,tasks)
                return dict(project=p.id,id=turn.id)
        else:
            try:
                change = propose(plan,base)
                candidate = change.assembly
                summary = report(db,current)["checks"] if current else {}
                preview = impact(base,candidate,summary)
                if not preview.changes:
                    content.update(message="Already matches the saved design. "+change.label+" · "+facts)
                elif (not current and not body.draft and change.label=="Explicit quantities"
                      and body.text.lower().strip().startswith("build ")):
                    immediate = candidate
                else:
                    turn.state = "review"
                    explanation = ("Proposed changes to the saved assembly." if current and
                                   all(o.action=="edit" for o in plan.operations)
                                   else change.label+" · "+describe(candidate))
                    content.update(message=explanation,
                        assembly=candidate.model_dump(),impact=preview.model_dump(),
                        partial=all(o.action=="edit" or (o.requirements and o.requirements.topology=="value" and
                            not o.requirements.objective) for o in plan.operations))
            except ValidationError as exc:
                content.update(message=exc.errors()[0]["msg"])
                turn.state="clarification"
            except ValueError as exc:
                content.update(message=str(exc))
                turn.state="clarification"
        turn.content=content
        if immediate:
            execute(ctx,turn,immediate,tasks)
        else:
            db.commit()
        return dict(project=p.id,id=turn.id)
    except IntegrityError:
        db.rollback()
        duplicate = existing(db,user.id,body)
        if duplicate:
            return duplicate
        raise HTTPException(409,"Concurrent change. Reload the project.") from None


def selection(ctx,turn,body,previewing=False):
    current = head(ctx,turn.parent)
    if turn.content["draft"]!=body.draft or time.time()-turn.created>900:
        raise HTTPException(409,"The draft changed or review expired. Resubmit for a fresh impact report.")
    base = Assembly.model_validate(current.payload) if current else Assembly()
    proposed = Assembly.model_validate(turn.content["assembly"])
    if body.revised is not None:
        if not turn.content.get("digest") or body.fields is not None:
            raise HTTPException(422,"Revise the full engineering proposal.")
        revised=body.revised
        locked={p.ref for p in base.layout.places if p.locked} if base.layout else set()
        if locked and (revised.layout!=base.layout or revised.parts!=base.parts or revised.pins!=base.pins):
            raise HTTPException(422,"Unlock the placement in Board first.")
        proposed=revised
    if body.fields is not None:
        if not turn.content["partial"]:
            raise HTTPException(422,"Apply the complete template.")
        try:
            proposed = subset(base,proposed,body.fields)
        except ValueError:
            raise HTTPException(422,"Select a consistent set of changes.") from None
    if turn.content.get("digest") and not previewing and body.digest!=digest(turn.owner,turn.project,turn.parent,proposed):
        raise HTTPException(409,"Review this exact draft before applying.")
    if turn.content.get("digest") and proposed==base:
        raise HTTPException(422,"No changes to approve.")
    if turn.content.get("digest") and proposed.board and proposed.layout:
        from app.core.pcb import derive
        if proposed.layout!=derive(proposed):
            raise HTTPException(422,"Refresh placement before approving this draft.")
    if inspect(proposed)["errors"]:
        raise HTTPException(422,"Check the circuit connections first.")
    return base,proposed,current


@router.post(path+"/{tid}/preview")
def preview(tid:str,body:Decision,ctx=Depends(scope)):
    turn = require(conversation(ctx).filter_by(id=tid,state="review").first())
    base,a,current=selection(ctx,turn,body,True)
    result=impact(base,a,report(ctx[0],current)["checks"] if current else {}).model_dump()
    if turn.content.get("digest"):
        result.update(candidate=a.model_dump(),digest=digest(turn.owner,turn.project,turn.parent,a))
    return result


@router.post(path+"/{tid}")
def resolve(tid:str,body: Decision,tasks: BackgroundTasks,ctx=Depends(scope)):
    db,p = ctx
    turn = require(conversation(ctx).filter_by(id=tid).first())
    if turn.state=="accepted" and body.choice=="apply":
        return dict(revision=turn.revision)
    if turn.state!="review":
        raise HTTPException(409,"Review already closed.")
    if body.choice=="apply":
        _,assembly,_ = selection(ctx,turn,body)
    if not conversation(ctx).filter_by(id=tid,state="review").update(dict(state="deciding")):
        raise HTTPException(409,"Review already closed.")
    if body.choice=="cancel":
        turn.state="cancelled"
        turn.content=dict(message="Cancelled. No design changes.")
        db.commit()
        return dict(revision=None)
    try:
        # Re-read the immutable head after the conditional review claim.
        head(ctx,turn.parent)
        execute(ctx,turn,assembly,tasks)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"The project changed. Refresh the proposal.") from None
    return dict(revision=turn.revision)
