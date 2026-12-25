from pydantic import BaseModel, Field, HttpUrl
from typing import List, Optional

class ApplicationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    base_url: HttpUrl
    environment: str = Field(default="QA", max_length=50)
    api_health_urls: List[HttpUrl] = []
    enabled: bool = True

class ApplicationOut(BaseModel):
    id: int
    name: str
    base_url: str
    environment: str
    api_health_urls: list
    enabled: bool
    class Config:
        from_attributes = True

class RunRequest(BaseModel):
    build_version: str = Field(default="local-build", min_length=1, max_length=100)

class DeploymentEvent(BaseModel):
    application_id: int
    build_version: str = Field(min_length=1, max_length=100)
