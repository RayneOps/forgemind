"""Claim existing jobs once. Keep child processes away from credentials and DB."""
import json,os,sys,time,subprocess,tempfile
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
import psutil
from app.database import SessionLocal
from app.models import Artifact,EngineeringJob as Job,Project
from .records import Run,Revision
from .contracts import REGISTRY
from .storage import store
from .package import digest,export,environment

LIMIT=int(os.getenv("CORE_SECONDS","30"))
MEMORY=int(os.getenv("CORE_MIB","512"))
MIME={"step":"model/step","stl":"model/stl","zip":"application/zip"}

class WorkerFailure(Exception):
    pass

def owned(db,j):
    return db.query(Project).filter_by(id=j.project_id,owner_id=j.owner_id,is_deleted=False).first() is not None

def execute(db,j,paths):
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        (folder/"input.json").write_text(json.dumps(j.inputs_json),encoding="utf8")
        env={k:v for k,v in os.environ.items() if k.upper() in
             {"PATH","SYSTEMROOT","TEMP","TMP","USERPROFILE","WINDIR","LOCALAPPDATA","SYSTEMDRIVE","COMSPEC","PATHEXT","APPDATA","PROGRAMFILES"}}
        env.update(PYTHONPATH=os.pathsep.join(p for p in sys.path if p and Path(p).is_absolute()),OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",XDG_CACHE_HOME=tmp)
        env["CORE_RC_SOLVER"] = os.getenv("CORE_RC_SOLVER", "rc_batch.v1")
        start=time.monotonic()
        with subprocess.Popen([sys.executable,"-m","app.core.child",tmp,*map(str,paths.values())],
                cwd=Path(__file__).resolve().parents[2],env=env,stdout=subprocess.DEVNULL) as proc:
            try:
                child=psutil.Process(proc.pid)
                while proc.poll() is None:
                    if time.monotonic()-start>LIMIT:
                        raise TimeoutError("Time budget exceeded")
                    try:
                        if child.memory_info().rss>MEMORY*1024**2:
                            raise MemoryError("Memory budget exceeded")
                    except psutil.NoSuchProcess:
                        break
                    db.refresh(j)
                    if j.status!="running" or not owned(db,j):
                        raise InterruptedError("Cancelled")
                    db.get(Run,j.id).heartbeat=time.time()
                    db.commit()
                    time.sleep(.3)
                if time.monotonic() - start > LIMIT:
                    raise TimeoutError("Time budget exceeded")
                if proc.wait()!=0:
                    stages=folder/"stages.json"
                    raise WorkerFailure(stages.read_text(encoding="utf8") if stages.exists() else "Check installed tools and limits.")
            finally:
                if proc.poll() is None:
                    proc.kill()
        return json.loads((folder/"output.json").read_bytes())

def dispatch(job_id: str):
    _dispatch(job_id)
    resume_waiting()


def resume_waiting():
    """Promote the next independent job under the existing unique owner lock."""
    from sqlalchemy.exc import IntegrityError
    with SessionLocal() as db:
        waiting = db.query(Job.id).join(Run,Run.id==Job.id).filter(
            Job.status=="waiting").order_by(Job.created_at).all()
        for (jid,) in waiting:
            try:
                if not db.query(Job).filter_by(id=jid,status="waiting").update(dict(status="queued")):
                    db.rollback()
                    continue
                db.get(Run,jid).active=db.get(Job,jid).owner_id
                db.commit()
            except IntegrityError:
                db.rollback()
                continue
            _dispatch(jid)


def _dispatch(job_id: str):
    paths={}
    with SessionLocal() as db:
        if not db.query(Job).filter_by(id=job_id,status="queued").update(
            dict(status="running",started_at=datetime.now(timezone.utc))):
            return
        run=db.get(Run,job_id)
        run.heartbeat=time.time()
        run.attempts+=1
        db.commit()
        start=time.monotonic()
        try:
            j=db.get(Job,job_id)
            rev=db.get(Revision,run.revision)
            if not owned(db,j) or rev.project_id!=j.project_id or rev.creator!=j.owner_id:
                raise InterruptedError("Ownership changed")
            formats=REGISTRY[j.inputs_json["model_id"]][2]
            ids={ext:str(uuid4()) for ext in formats}
            paths={ext:store.path(j.project_id,rev.id,key,ext) for ext,key in ids.items()}
            source = rev.frozen.get("trace_source")
            if source:
                from .snapshots import reassess
                result = reassess(db, j, source)
            else:
                result=execute(db,j,paths)
            run.manifest=environment()|dict(job=j.id,revision=rev.id,created=rev.created,
                runtime_s=time.monotonic()-start,physical="no physical evidence",catalogue="0.1.0")
            export_start = time.monotonic()
            run.manifest = run.manifest | {k: result[k] for k in ("solver_version", "settings_version", "timing") if k in result}
            if "zip" in paths:
                export(paths["zip"],rev.frozen,result,run.manifest)
            storage_start = time.monotonic()
            files=[]
            for ext,path in paths.items():
                data=path.read_bytes()
                if not data:
                    raise ValueError("Empty output")
                meta=dict(format=ext,mime=MIME[ext],sha256=digest(data),size=len(data),revision=rev.id,
                    job=j.id,versions=run.manifest["versions"],checks=result.get("checks"),verdict=result["verdict"])
                artifact=Artifact(id=ids[ext],project_id=j.project_id,name="experiment."+ext,
                    artifact_type=j.operation,domain=j.domain,metadata_json=meta,
                    verification_state="geometry_validated" if ext!="zip" else "simulation_completed")
                db.add(artifact)
                files.append(meta|dict(id=artifact.id))
            db.flush()
            now = time.monotonic()
            run.manifest = run.manifest | dict(export_s=storage_start-export_start,
                storage_s=now-storage_start, runtime_s=now-start)
            if not owned(db,j) or not db.query(Job).filter_by(id=job_id,status="running").update(dict(
                    outputs_json=result|dict(files=files),artifact_id=files[0]["id"],status="completed",
                    logs="Validated frozen input. "+("Saved, reopened STEP and checked binary STL." if "step" in paths else "Compared baseline, refined and analytical voltage." if "cases" in result else "Nodal residual and power balance checked." if "nodes_V" in result else "Computed development model and checked independent reference."),
                    completed_at=datetime.now(timezone.utc))):
                raise InterruptedError("Cancelled")
            run.active=None
            db.commit()
        except Exception as exc:
            db.rollback()
            for path in paths.values():
                path.unlink(missing_ok=True)
            j=db.get(Job,job_id)
            run=db.get(Run,job_id)
            retry=type(exc) in (OSError,BlockingIOError) and run.attempts<2 and j.status=="running"
            j.status="queued" if retry else "cancelled" if j.status=="cancelled" or isinstance(exc,InterruptedError) else "failed"
            j.logs=type(exc).__name__+" · "+(str(exc) if isinstance(exc,(TimeoutError,MemoryError,InterruptedError,WorkerFailure)) else "Inconclusive. Check tools, storage and inputs.")
            if not retry:
                run.active=None
                j.completed_at=datetime.now(timezone.utc)
            db.commit()
            if retry:
                _dispatch(job_id)

def expire_abandoned(job_id: str, heartbeat: float):
    """A fast API restart can initially see an orphan with a fresh heartbeat."""
    with SessionLocal() as db:
        run = db.get(Run, job_id)
        if not run or not run.active or run.heartbeat != heartbeat:
            return
        if not db.query(Job).filter(Job.id == job_id, Job.status == "running").update(
            dict(status="failed", logs="Stale heartbeat. Inconclusive.",
                 completed_at=datetime.now(timezone.utc))
        ):
            return
        run.active = None
        db.commit()
    resume_waiting()


def recover():
    from threading import Thread, Timer
    with SessionLocal() as db:
        for run in db.query(Run).filter(Run.active!=None):
            j=db.get(Job,run.id)
            if j.status=="queued":
                Thread(target=dispatch,args=(run.id,),daemon=True).start()
            elif j.status=="cancelled" or (run.heartbeat or 0)<time.time()-LIMIT-5:
                run.active=None
                if j.status=="running":
                    j.status="failed"
                    j.logs="Stale heartbeat. Inconclusive."
            elif j.status == "running":
                # Do not relaunch native work. Only expire an unchanged claim.
                delay = max(1, run.heartbeat + LIMIT + 6 - time.time())
                timer = Timer(delay, expire_abandoned, args=(j.id, run.heartbeat))
                timer.daemon = True
                timer.start()
        db.commit()
    Thread(target=resume_waiting,daemon=True).start()
