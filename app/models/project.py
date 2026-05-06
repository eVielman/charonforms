from typing import Optional
from sqlmodel import SQLModel, Field

class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: str = Field(index=True, unique=True)
    public_api_key: str = Field(index=True, unique=True)
    private_api_key: str = Field(index=True, unique=True)
    name: str
    is_active: bool = Field(default=True)
