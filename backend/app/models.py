from sqlalchemy import Column, Integer, String, DateTime, Enum as SqlEnum
import enum
from datetime import datetime
from .db import Base

class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    # Using String for simplicity in job_id if we want UUID, but int is fine for MVP. 
    # Let's stick to int ID or UUID string? Prompt says "returns job_id". 
    # Let's use string/uuid for robustness/urls, but autoincrement int is easier for simple db.
    # Let's use a UUID string for the external ID to avoid enumeration or clashes if we restart DB.
    job_uid = Column(String, unique=True, index=True)
    
    status = Column(String, default=JobStatus.QUEUED)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    
    input_file_path = Column(String)
    output_dir_path = Column(String)
    error_message = Column(String, nullable=True)

