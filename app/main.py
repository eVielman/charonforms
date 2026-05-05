from fastapi import FastAPI
from app.db.database import create_db_and_tables
from app.routes import submissions, projects

app = FastAPI(title="CharonForms API")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

# Include routes
app.include_router(submissions.router)
app.include_router(projects.router)

@app.get("/health")
def health_check():
    return {"status": "healthy"}
