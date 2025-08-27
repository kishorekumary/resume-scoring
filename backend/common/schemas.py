from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import UUID
from enum import Enum


class JobStatus(str, Enum):
    queued = "queued"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class ResumeOut(BaseModel):
    id: UUID
    filename: str
    status: JobStatus
    score: Optional[float] = None
    details: Optional[Dict[str, Any]] = None


class Config:
    orm_mode =  True