import os
import shutil
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from redis import Redis
from rq import Queue

from ..db import get_db
from ..models import Job, JobStatus
from ..schemas import JobResponse, JobList

router = APIRouter()

# Configuration
STORAGE_ROOT = os.environ.get("STORAGE_ROOT", "storage")
UPLOAD_DIR = os.path.join(STORAGE_ROOT, "uploads")
OUTPUT_DIR = os.path.join(STORAGE_ROOT, "outputs")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")

# Ensure dirs exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Queue connection
try:
    redis_conn = Redis.from_url(REDIS_URL)
    job_queue = Queue(connection=redis_conn)
except Exception:
    job_queue = None # Handler validation later if needed, or fail hard if preferred. 

@router.get("/health")
def health_check():
    return {"status": "ok"}

@router.post("/upload", response_model=JobResponse)
def create_upload_job(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    if not file.filename.endswith(".blend"):
        raise HTTPException(status_code=400, detail="Only .blend files are allowed")

    # Generate Job ID
    job_uid = str(uuid.uuid4())
    
    # Paths
    job_upload_dir = os.path.join(UPLOAD_DIR, job_uid)
    os.makedirs(job_upload_dir, exist_ok=True)
    
    file_path = os.path.join(job_upload_dir, "scene.blend")
    job_output_dir = os.path.join(OUTPUT_DIR, job_uid)
    
    # Save File
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # Create DB Entry
    db_job = Job(
        job_uid=job_uid,
        status=JobStatus.QUEUED,
        input_file_path=file_path,
        output_dir_path=job_output_dir
    )
    db.add(db_job)
    db.commit()
    db.refresh(db_job)

    # Enqueue Worker Job
    # We pass the job_id (db integer) or job_uid. Let's pass job_uid to be consistent.
    # The worker function 'worker.process_job' doesn't exist yet but we name it here.
    if job_queue:
        job_queue.enqueue("worker.process_job", job_uid, job_timeout="10m")
    
    return JobResponse(
        id=db_job.job_uid,
        status=db_job.status,
        created_at=db_job.created_at
    )

@router.get("/jobs", response_model=JobList)
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    # Map to schema manually or let pydantic handle if fields match
    # Schema expects 'id' but model has 'id' (int) and 'job_uid' (str).
    # We want to return job_uid as id.
    response_list = []
    for j in jobs:
        response_list.append(JobResponse(
            id=j.job_uid,
            status=j.status,
            created_at=j.created_at,
            started_at=j.started_at,
            ended_at=j.ended_at,
            error_message=j.error_message
        ))
    return JobList(jobs=response_list)

@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.job_uid == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return JobResponse(
        id=job.job_uid,
        status=job.status,
        created_at=job.created_at,
        started_at=job.started_at,
        ended_at=job.ended_at,
        error_message=job.error_message
        # logic for preview_url would go here, e.g. checking if output exists
    )
