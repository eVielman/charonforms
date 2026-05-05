from fastapi import APIRouter, Depends, HTTPException, Header, Request
from sqlmodel import Session, select
from app.db.database import get_session
from app.models.submission import Submission
from app.models.project import Project
from typing import List, Optional, Union
import os

router = APIRouter()

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "changeme")

async def get_current_project(
    x_api_key: Optional[str] = Header(None),
    session: Session = Depends(get_session)
) -> Union[str, Project]:
    """
    Returns 'admin' if master key is used, 
    otherwise returns the Project object if a project key is used.
    """
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API Key required")
    
    if x_api_key == ADMIN_API_KEY:
        return "admin"
    
    project = session.exec(select(Project).where(Project.api_key == x_api_key)).first()
    if not project:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    
    if not project.is_active:
        raise HTTPException(status_code=403, detail="Project is inactive")
        
    return project

@router.post("/submit", tags=["Public/Auth"])
async def submit_form(
    request: Request,
    project_id: str,
    session: Session = Depends(get_session),
    current_auth: Union[str, Project] = Depends(get_current_project)
):
    # Authorization check
    if current_auth != "admin":
        if current_auth.project_id != project_id:
            raise HTTPException(status_code=403, detail="Not authorized for this project")

    # Determine data source
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        data = await request.json()
    else:
        form_data = await request.form()
        data = dict(form_data)

    # Honeypot Protection
    honeypot_fields = ["_honeypot", "website", "extra_info"]
    for field in honeypot_fields:
        if data.get(field):
            return {"status": "ok"}

    # Clean payload
    payload = {k: v for k, v in data.items() if k not in honeypot_fields}
    
    if not payload:
        raise HTTPException(status_code=400, detail="Empty submission")

    # Save to DB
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
    current_auth: Union[str, Project] = Depends(get_current_project)
):
    statement = select(Submission)
    
    # Isolation logic
    if current_auth == "admin":
        if project_id:
            statement = statement.where(Submission.project_id == project_id)
    else:
        # User can only see their own project
        if project_id and project_id != current_auth.project_id:
            raise HTTPException(status_code=403, detail="Not authorized for this project")
        statement = statement.where(Submission.project_id == current_auth.project_id)
    
    results = session.exec(statement).all()
    return results

@router.get("/submissions/{submission_id}", response_model=Submission, tags=["Private"])
def get_submission(
    submission_id: int,
    session: Session = Depends(get_session),
    current_auth: Union[str, Project] = Depends(get_current_project)
):
    submission = session.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    # Isolation check
    if current_auth != "admin" and submission.project_id != current_auth.project_id:
        raise HTTPException(status_code=403, detail="Access denied")
        
    return submission
