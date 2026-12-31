"""
Engineering operations router — real tool execution, never fabricated results.
"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app import models
from app.auth import get_current_user
from app.domain_registry import get_domain
from app.workers import control_worker, firmware_worker, electronics_worker, cad_worker

router = APIRouter(prefix="/engineering", tags=["engineering"])


def _job_to_dict(j: models.EngineeringJob) -> dict:
    return {
        "id": j.id,
        "project_id": j.project_id,
        "operation": j.operation,
        "domain": j.domain,
        "status": j.status,
        "inputs_json": j.inputs_json,
        "outputs_json": j.outputs_json,
        "logs": j.logs,
        "error_message": j.error_message,
        "started_at": j.started_at.isoformat() if j.started_at else None,
        "completed_at": j.completed_at.isoformat() if j.completed_at else None,
        "created_at": j.created_at.isoformat(),
    }


@router.get("/domains")
def list_domains():
    from app.domain_registry import list_domains as _list
    return _list()


@router.get("/domains/{domain_id}")
def get_domain_info(domain_id: str):
    d = get_domain(domain_id)
    if not d:
        raise HTTPException(status_code=404, detail="Domain not found")
    return d


# ─── Control Systems ──────────────────────────────────────────────────────────

class TransferFunctionSpec(BaseModel):
    numerator: list[float]      # e.g. [1] for G(s) = 1/(s+1)
    denominator: list[float]    # e.g. [1, 1]
    t_end: float = 10.0
    dt: float = 0.01
    pid_kp: Optional[float] = None
    pid_ki: Optional[float] = None
    pid_kd: Optional[float] = None


@router.post("/projects/{project_id}/control/analyze")
def analyze_control_system(
    project_id: str,
    spec: TransferFunctionSpec,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_project(db, project_id, current_user.id)
    job = models.EngineeringJob(
        project_id=project_id,
        owner_id=current_user.id,
        operation="control_analysis",
        domain="control_systems",
        status="queued",
        inputs_json=spec.model_dump(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_job, job.id, "control_analysis", spec.model_dump(), project_id, current_user.id)
    _check_project(db,job.project_id,current_user.id)
    return _job_to_dict(job)


# ─── Firmware ─────────────────────────────────────────────────────────────────

class FirmwareSpec(BaseModel):
    language: str = "c"        # "c" or "cpp"
    board: str = "generic"
    description: str
    peripherals: list[str] = []   # ["gpio", "uart", "i2c", etc.]
    source_code: Optional[str] = None   # user can provide code to compile


@router.post("/projects/{project_id}/firmware/compile")
def compile_firmware(
    project_id: str,
    spec: FirmwareSpec,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_project(db, project_id, current_user.id)
    job = models.EngineeringJob(
        project_id=project_id,
        owner_id=current_user.id,
        operation="firmware_compile",
        domain="firmware",
        status="queued",
        inputs_json=spec.model_dump(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_job, job.id, "firmware_compile", spec.model_dump(), project_id, current_user.id)
    _check_project(db,job.project_id,current_user.id)
    return _job_to_dict(job)


# ─── Electronics ──────────────────────────────────────────────────────────────

class CircuitSpec(BaseModel):
    circuit_type: str   # "resistor_network", "voltage_divider", "rc_filter", "power_budget"
    components: list[dict]   # list of component dicts with type, value, unit
    supply_voltage: Optional[float] = None
    frequency: Optional[float] = None


@router.post("/projects/{project_id}/electronics/analyze")
def analyze_circuit(
    project_id: str,
    spec: CircuitSpec,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_project(db, project_id, current_user.id)
    job = models.EngineeringJob(
        project_id=project_id,
        owner_id=current_user.id,
        operation="circuit_analysis",
        domain="electronics",
        status="queued",
        inputs_json=spec.model_dump(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_job, job.id, "circuit_analysis", spec.model_dump(), project_id, current_user.id)
    _check_project(db,job.project_id,current_user.id)
    return _job_to_dict(job)


# ─── CAD ──────────────────────────────────────────────────────────────────────

class CADSpec(BaseModel):
    geometry_type: str   # "box", "cylinder", "enclosure", "bracket"
    units: str = "mm"
    parameters: dict    # e.g. {"width": 100, "height": 50, "depth": 30, "wall_thickness": 2}
    export_formats: list[str] = ["step", "stl"]


@router.post("/projects/{project_id}/cad/generate")
def generate_cad(
    project_id: str,
    spec: CADSpec,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_project(db, project_id, current_user.id)
    job = models.EngineeringJob(
        project_id=project_id,
        owner_id=current_user.id,
        operation="cad_generate",
        domain="mechanical",
        status="queued",
        inputs_json=spec.model_dump(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_job, job.id, "cad_generate", spec.model_dump(), project_id, current_user.id)
    _check_project(db,job.project_id,current_user.id)
    return _job_to_dict(job)


# ─── Job Management ───────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/jobs")
def list_jobs(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_project(db, project_id, current_user.id)
    jobs = db.query(models.EngineeringJob).filter(
        models.EngineeringJob.project_id == project_id,
        models.EngineeringJob.owner_id == current_user.id,
    ).order_by(models.EngineeringJob.created_at.desc()).all()
    return [_job_to_dict(j) for j in jobs]


@router.get("/jobs/{job_id}")
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    job = db.query(models.EngineeringJob).filter(
        models.EngineeringJob.id == job_id,
        models.EngineeringJob.owner_id == current_user.id,
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    _check_project(db,job.project_id,current_user.id)
    return _job_to_dict(job)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _check_project(db: Session, project_id: str, user_id: str):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == user_id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _run_job(job_id: str, operation: str, inputs: dict, project_id: str, user_id: str):
    """Execute engineering job in background. Updates job status in DB."""
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        job = db.query(models.EngineeringJob).filter(models.EngineeringJob.id == job_id).first()
        if not job or job.owner_id != user_id or job.project_id != project_id:
            return
        _check_project(db, project_id, user_id)
        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        db.commit()

        try:
            if operation == "control_analysis":
                result = control_worker.run_analysis(inputs)
            elif operation == "firmware_compile":
                result = firmware_worker.compile_firmware(inputs)
            elif operation == "circuit_analysis":
                result = electronics_worker.analyze_circuit(inputs)
            elif operation == "cad_generate":
                result = cad_worker.generate_part(inputs)
            else:
                result = {"error": f"Unknown operation: {operation}"}

            if result.get("success"):
                job.status = "completed"
                job.outputs_json = result
                job.logs = result.get("logs", "")

                # Create artifact for completed jobs
                artifact = models.Artifact(
                    project_id=project_id,
                    name=f"{operation} result",
                    artifact_type=operation,
                    domain=job.domain,
                    content_json=result,
                    verification_state=result.get("verification_state", "calculated"),
                )
                db.add(artifact)
                db.flush()
                job.artifact_id = artifact.id
            else:
                job.status = "failed"
                job.outputs_json = result
                job.error_message = result.get("error", "Unknown error")
                job.logs = result.get("logs", "")

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)

        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        db.close()
