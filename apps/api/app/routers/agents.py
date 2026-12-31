"""
Agent orchestration router.

Architecture:
- Built-in coordinator (Ruflo not viable without Docker/production infra)
- Provider-independent model interface (OpenAI-compatible)
- Tasks persist in PostgreSQL — agent memory is NOT authoritative
- Structured tool-calling, not unrestricted code execution
"""
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app import models
from app.auth import get_current_user
from app.services.orchestrator import EngineeringOrchestrator

router = APIRouter(prefix="/agents", tags=["agents"])


class ObjectiveRequest(BaseModel):
    objective: str
    domain_hints: list[str] = []
    context: Optional[dict] = None


class TaskRequest(BaseModel):
    agent_type: str
    task_description: str
    inputs: Optional[dict] = None


def _task_to_dict(t: models.AgentTask) -> dict:
    return {
        "id": t.id,
        "project_id": t.project_id,
        "agent_type": t.agent_type,
        "task_description": t.task_description,
        "status": t.status,
        "inputs_json": t.inputs_json,
        "outputs_json": t.outputs_json,
        "reasoning": t.reasoning,
        "created_at": t.created_at.isoformat(),
        "updated_at": t.updated_at.isoformat(),
        "children": [],
    }


@router.post("/projects/{project_id}/plan")
def create_engineering_plan(
    project_id: str,
    req: ObjectiveRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Submit an engineering objective. The coordinator decomposes it into tasks
    and selects specialists. Returns the coordinator task immediately;
    subtasks are created asynchronously.
    """
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    coordinator_task = models.AgentTask(
        project_id=project_id,
        agent_type="coordinator",
        task_description=f"Plan engineering workflow for: {req.objective}",
        status="pending",
        inputs_json={"objective": req.objective, "domain_hints": req.domain_hints, "context": req.context},
    )
    db.add(coordinator_task)
    db.commit()
    db.refresh(coordinator_task)

    background_tasks.add_task(
        _run_orchestration,
        coordinator_task.id,
        current_user.id,
        project_id,
        req.objective,
        req.domain_hints,
        project.metadata_json or {},
    )

    return _task_to_dict(coordinator_task)


@router.post("/projects/{project_id}/tasks")
def create_agent_task(
    project_id: str,
    req: TaskRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Manually dispatch a task to a specific specialist."""
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    VALID_AGENTS = [
        "coordinator", "requirements", "mechanical", "electronics",
        "firmware", "robotics", "simulation", "control", "manufacturing", "verification", "documentation"
    ]
    if req.agent_type not in VALID_AGENTS:
        raise HTTPException(status_code=422, detail=f"Unknown agent type. Valid: {VALID_AGENTS}")

    task = models.AgentTask(
        project_id=project_id,
        agent_type=req.agent_type,
        task_description=req.task_description,
        status="pending",
        inputs_json=req.inputs or {},
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_to_dict(task)


@router.get("/projects/{project_id}/tasks")
def list_tasks(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first() or (_ for _ in ()).throw(HTTPException(status_code=404, detail="Project not found"))

    tasks = db.query(models.AgentTask).filter(
        models.AgentTask.project_id == project_id,
        models.AgentTask.parent_task_id == None,
    ).order_by(models.AgentTask.created_at.desc()).all()
    return [_task_to_dict(t) for t in tasks]


@router.get("/tasks/{task_id}")
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    task = db.query(models.AgentTask).filter(models.AgentTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    project = db.query(models.Project).filter(
        models.Project.id == task.project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Task not found")
    d = _task_to_dict(task)
    d["children"] = [_task_to_dict(c) for c in task.children]
    return d


def _run_orchestration(task_id: str, owner_id: str, project_id: str, objective: str, domain_hints: list, project_context: dict):
    """Run the engineering coordinator in background."""
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        task = db.query(models.AgentTask).filter(models.AgentTask.id == task_id).first()
        if not task or task.project_id != project_id or not db.query(models.Project).filter_by(id=project_id,owner_id=owner_id,is_deleted=False).first():
            return
        task.status = "in_progress"
        db.commit()

        orchestrator = EngineeringOrchestrator(db, project_id, task_id)
        result = orchestrator.plan(objective, domain_hints, project_context)

        task.status = "planned"
        task.outputs_json = result
        task.reasoning = result.get("reasoning", "")
        db.commit()
    except Exception as e:
        if task:
            task.status = "failed"
            task.outputs_json = {"error": str(e)}
            db.commit()
    finally:
        db.close()
