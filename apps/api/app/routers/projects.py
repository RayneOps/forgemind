from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app import models
from app.auth import get_current_user

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    title: str
    description: Optional[str] = None
    domain: Optional[str] = None
    metadata_json: Optional[dict] = None


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    domain: Optional[str] = None
    status: Optional[str] = None
    metadata_json: Optional[dict] = None


class RequirementCreate(BaseModel):
    req_type: str = "functional"
    text: str
    priority: str = "medium"


def _project_to_dict(p: models.Project) -> dict:
    return {
        "id": p.id,
        "title": p.title,
        "description": p.description,
        "domain": p.domain,
        "status": p.status,
        "metadata_json": p.metadata_json,
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat(),
        "owner_id": p.owner_id,
    }


@router.get("")
def list_projects(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    projects = (
        db.query(models.Project)
        .filter(models.Project.owner_id == current_user.id, models.Project.is_deleted == False)
        .order_by(models.Project.updated_at.desc())
        .all()
    )
    return [_project_to_dict(p) for p in projects]


@router.post("", status_code=201)
def create_project(
    req: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = models.Project(
        owner_id=current_user.id,
        title=req.title,
        description=req.description,
        domain=req.domain,
        metadata_json=req.metadata_json or {},
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _project_to_dict(project)


@router.get("/{project_id}")
def get_project(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return _project_to_dict(project)


@router.patch("/{project_id}")
def update_project(
    project_id: str,
    req: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    for field, value in req.model_dump(exclude_none=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return _project_to_dict(project)


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project.is_deleted = True
    db.commit()


@router.get("/{project_id}/requirements")
def list_requirements(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    reqs = db.query(models.ProjectRequirement).filter(
        models.ProjectRequirement.project_id == project_id,
        models.ProjectRequirement.status == "active",
    ).all()
    return [{"id": r.id, "req_type": r.req_type, "text": r.text, "priority": r.priority} for r in reqs]


@router.post("/{project_id}/requirements", status_code=201)
def add_requirement(
    project_id: str,
    req: RequirementCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    r = models.ProjectRequirement(
        project_id=project_id,
        req_type=req.req_type,
        text=req.text,
        priority=req.priority,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "req_type": r.req_type, "text": r.text, "priority": r.priority}


@router.get("/{project_id}/artifacts")
def list_artifacts(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == current_user.id,
        models.Project.is_deleted == False,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    artifacts = db.query(models.Artifact).filter(
        models.Artifact.project_id == project_id,
        models.Artifact.is_deleted == False,
    ).order_by(models.Artifact.created_at.desc()).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "artifact_type": a.artifact_type,
            "domain": a.domain,
            "version": a.version,
            "verification_state": a.verification_state,
            "created_at": a.created_at.isoformat(),
        }
        for a in artifacts
    ]
