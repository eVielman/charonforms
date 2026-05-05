import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool
from app.main import app
from app.db.database import get_session
from app.models.project import Project
import os

@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session

@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session
    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

@pytest.fixture(name="admin_key")
def admin_key_fixture():
    key = "superadmin"
    os.environ["ADMIN_API_KEY"] = key
    from app.routes import submissions, projects
    submissions.ADMIN_API_KEY = key
    projects.ADMIN_API_KEY = key
    return key

def test_admin_create_project(client: TestClient, admin_key: str):
    response = client.post(
        "/admin/projects/?project_id=site-a&name=Site%20A",
        headers={"x-api-key": admin_key}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["project_id"] == "site-a"
    assert "api_key" in data

def test_user_submit_and_read_isolation(client: TestClient, admin_key: str):
    # 1. Admin creates two projects
    resp_a = client.post("/admin/projects/?project_id=site-a&name=A", headers={"x-api-key": admin_key})
    key_a = resp_a.json()["api_key"]
    
    resp_b = client.post("/admin/projects/?project_id=site-b&name=B", headers={"x-api-key": admin_key})
    key_b = resp_b.json()["api_key"]
    
    # 2. Site A submits data
    client.post("/submit?project_id=site-a", json={"msg": "from a"}, headers={"x-api-key": key_a})
    
    # 3. Site B submits data
    client.post("/submit?project_id=site-b", json={"msg": "from b"}, headers={"x-api-key": key_b})
    
    # 4. Site A tries to read all
    resp = client.get("/submissions", headers={"x-api-key": key_a})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["project_id"] == "site-a"
    
    # 5. Site A tries to read Site B's project specifically
    resp = client.get("/submissions?project_id=site-b", headers={"x-api-key": key_a})
    assert resp.status_code == 403
    
    # 6. Admin can read everything
    resp = client.get("/submissions", headers={"x-api-key": admin_key})
    assert len(resp.json()) == 2
