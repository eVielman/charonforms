from fastapi import APIRouter, Depends, HTTPException, Header
from sqlmodel import Session, select
from app.db.database import get_session
from app.models.project import Project
from typing import List, Optional
import os
import secrets

router = APIRouter(prefix="/admin/projects", tags=["Admin"])

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "changeme")

def verify_admin_key(x_api_key: Optional[str] = Header(None)):
    if x_api_key != ADMIN_API_KEY:
        raise HTTPException(status_code=403, detail="Forbidden: Invalid Admin API Key")
    return x_api_key

@router.post("/", response_model=Project)
def create_project(
    project_id: str,
    name: str,
    session: Session = Depends(get_session),
    _ = Depends(verify_admin_key)
):
    existing = session.exec(select(Project).where(Project.project_id == project_id)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Project ID already exists")
    
    # Generate two keys
    public_key = "pub_" + secrets.token_urlsafe(32)
    private_key = "priv_" + secrets.token_urlsafe(32)
    
    project = Project(
        project_id=project_id,
        name=name,
        public_api_key=public_key,
        private_api_key=private_key
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project

@router.get("/", response_model=List[Project])
def list_projects(
    session: Session = Depends(get_session),
    _ = Depends(verify_admin_key)
):
    projects = session.exec(select(Project)).all()
    return projects

@router.delete("/{project_id}")
def delete_project(
    project_id: str,
    session: Session = Depends(get_session),
    _ = Depends(verify_admin_key)
):
    project = session.exec(select(Project).where(Project.project_id == project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    session.delete(project)
    session.commit()
    return {"status": "ok"}
