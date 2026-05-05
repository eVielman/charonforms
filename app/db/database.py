import os
from sqlmodel import SQLModel, create_engine, Session
from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv("DB_NAME", "charonforms.db")
DB_PATH = f"sqlite:///./data/{DB_NAME}"

# Ensure data directory exists
os.makedirs("./data", exist_ok=True)

engine = create_engine(DB_PATH, connect_args={"check_same_thread": False})

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
