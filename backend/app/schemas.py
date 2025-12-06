from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from .models import JobStatus

class JobBase(BaseModel):
    pass

class JobCreate(JobBase):
    pass

class JobResponse(BaseModel):
    id: str  # responding with job_uid
    status: JobStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    output_preview_url: Optional[str] = None # For the viewer logic later
    error_message: Optional[str] = None

    class Config:
        from_attributes = True

class JobList(BaseModel):
    jobs: List[JobResponse]
