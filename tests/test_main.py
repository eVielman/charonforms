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

def test_dual_key_auth(client: TestClient, admin_key: str):
    # 1. Create project
    resp = client.post("/admin/projects/?project_id=test&name=Test", headers={"x-api-key": admin_key})
    keys = resp.json()
    pub_key = keys["public_api_key"]
    priv_key = keys["private_api_key"]
    
    # 2. Public key can POST
    resp = client.post("/submit?project_id=test", json={"data": "pub"}, headers={"x-api-key": pub_key})
    assert resp.status_code == 200
    
    # 3. Public key CANNOT READ
    resp = client.get("/submissions", headers={"x-api-key": pub_key})
    assert resp.status_code == 403
    
    # 4. Private key can POST
    resp = client.post("/submit?project_id=test", json={"data": "priv"}, headers={"x-api-key": priv_key})
    assert resp.status_code == 200
    
    # 5. Private key CAN READ
    resp = client.get("/submissions", headers={"x-api-key": priv_key})
    assert resp.status_code == 200
    assert len(resp.json()) == 2
