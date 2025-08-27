from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, Any
from uuid import UUID
from enum import Enum
# from uuid import UUID  # use only if your DB id is actually UUID

class JobStatus(str, Enum):
    queued = "queued"
    processing = "processing"
    completed = "completed"
    failed = "failed"

class ResumeOut(BaseModel):
    # enable parsing from SQLAlchemy objects
    model_config = ConfigDict(from_attributes=True)

    # if your DB id is INT:
    #id: int
    # if it’s truly UUID in DB, switch to:
    id: UUID
    filename: str
    status: JobStatus
    score: Optional[float] = None
    details: Optional[Dict[str, Any]] = None