from fastapi import APIRouter, Depends, HTTPException, Header, Request
from sqlmodel import Session, select, or_
from app.db.database import get_session
from app.models.submission import Submission
from app.models.project import Project
from typing import List, Optional, Union
from dataclasses import dataclass
import os

router = APIRouter()

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "changeme")

@dataclass
class AuthContext:
    role: str  # "admin", "project_public", "project_private"
    project_id: Optional[str] = None

async def get_auth_context(
    x_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
    session: Session = Depends(get_session)
) -> AuthContext:
    # Extract API Key from either header
    api_key = x_api_key
    if not api_key and authorization:
        if authorization.startswith("Bearer "):
            api_key = authorization.split(" ")[1]
        else:
            api_key = authorization

    if not api_key:
        raise HTTPException(status_code=401, detail="API Key required")
    
    if api_key == ADMIN_API_KEY:
        return AuthContext(role="admin")
    
    # Check for project keys
    project = session.exec(
        select(Project).where(
            or_(
                Project.private_api_key == api_key,
                Project.public_api_key == api_key
            )
        )
    ).first()

    if not project:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    
    if not project.is_active:
        raise HTTPException(status_code=403, detail="Project is inactive")

    role = "project_private" if api_key == project.private_api_key else "project_public"
    return AuthContext(role=role, project_id=project.project_id)

@router.post("/submit", tags=["Public/Auth"])
async def submit_form(
    request: Request,
    project_id: str,
    session: Session = Depends(get_session),
    auth: AuthContext = Depends(get_auth_context)
):
    if auth.role != "admin":
        if auth.project_id != project_id:
            raise HTTPException(status_code=403, detail="Not authorized for this project")

    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        data = await request.json()
    else:
        form_data = await request.form()
        data = dict(form_data)

    honeypot_fields = ["_honeypot", "website", "extra_info"]
    for field in honeypot_fields:
        if data.get(field):
            return {"status": "ok"}

    payload = {k: v for k, v in data.items() if k not in honeypot_fields}
    
    if not payload:
        raise HTTPException(status_code=400, detail="Empty submission")

    client_ip = request.client.host if request.client else None
    
    submission = Submission(
        project_id=project_id,
        payload=payload,
        ip_address=client_ip
    )
    
    session.add(submission)
    session.commit()
    session.refresh(submission)

    return {"status": "ok"}

@router.get("/submissions", response_model=List[Submission], tags=["Private"])
def list_submissions(
    project_id: Optional[str] = None,
    session: Session = Depends(get_session),
    auth: AuthContext = Depends(get_auth_context)
):
    if auth.role == "project_public":
        raise HTTPException(status_code=403, detail="Public keys cannot read submissions")

    statement = select(Submission)
    
    if auth.role == "admin":
        if project_id:
            statement = statement.where(Submission.project_id == project_id)
    else:
        if project_id and project_id != auth.project_id:
            raise HTTPException(status_code=403, detail="Not authorized for this project")
        statement = statement.where(Submission.project_id == auth.project_id)
    
    results = session.exec(statement).all()
    return results

@router.get("/submissions/{submission_id}", response_model=Submission, tags=["Private"])
def get_submission(
    submission_id: int,
    session: Session = Depends(get_session),
    auth: AuthContext = Depends(get_auth_context)
):
    if auth.role == "project_public":
        raise HTTPException(status_code=403, detail="Public keys cannot read submissions")

    submission = session.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    if auth.role != "admin" and submission.project_id != auth.project_id:
        raise HTTPException(status_code=403, detail="Access denied")
        
    return submission
