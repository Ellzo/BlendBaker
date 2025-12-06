import os
import time
import subprocess
import redis
from rq import Worker, Queue, Connection
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# We need to import the DB models. 
# Since worker is in a subdir, we need to adjust sys.path or use relative imports if package.
# Easier to just replicate the DB connection or add project root to path.
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.models import Job, JobStatus
from backend.app.db import Base

# Configuration
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
BLENDER_EXECUTABLE = os.environ.get("BLENDER_EXECUTABLE", "blender")
STORAGE_ROOT = os.environ.get("STORAGE_ROOT", "storage")
WORKER_MODE = os.environ.get("WORKER_MODE", "blender") # 'blender' or 'mock'

# DB Setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./storage/blendbaker.db" # Assumes running from root or adjusting path
if os.environ.get("DB_PATH"):
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.environ.get('DB_PATH')}"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    return SessionLocal()

def run_blender_bake(input_path, output_dir, job_uid):
    """Run Blender headless to bake."""
    script_path = os.path.join(os.path.dirname(__file__), "blender_scripts", "bake.py")
    
    # Ensure output dir exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Command: blender -b -P bake.py -- --input <path> --output <path>
    cmd = [
        BLENDER_EXECUTABLE,
        "-b",
        "-P", script_path,
        "--",
        "--input", input_path,
        "--output", output_dir
    ]
    
    print(f"Running blender: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            check=True
        )
        print("Blender output:", result.stdout)
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        print("Blender failed:", e.stderr)
        return False, e.stderr

def run_mock_bake(input_path, output_dir, job_uid):
    """Mock bake for fast dev without Blender."""
    print(f"Mock baking {input_path} to {output_dir}")
    time.sleep(2) # Simulate work
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Create dummy output files
    with open(os.path.join(output_dir, "preview.txt"), "w") as f:
        f.write(f"Baked result for {job_uid}")
    
    return True, "Mock bake success"

def process_job(job_uid):
    print(f"Processing job {job_uid}")
    db = get_db()
    job = db.query(Job).filter(Job.job_uid == job_uid).first()
    
    if not job:
        print(f"Job {job_uid} not found in DB")
        return
    
    # Update status to processing
    job.status = JobStatus.PROCESSING
    job.started_at = datetime.utcnow()
    db.commit()
    
    try:
        success = False
        logs = ""
        
        if WORKER_MODE == "mock":
            success, logs = run_mock_bake(job.input_file_path, job.output_dir_path, job_uid)
        else:
            success, logs = run_blender_bake(job.input_file_path, job.output_dir_path, job_uid)
            
        # Write logs
        log_path = os.path.join(STORAGE_ROOT, "logs", f"{job_uid}.log")
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "w") as f:
            f.write(logs)

        if success:
            job.status = JobStatus.DONE
        else:
            job.status = JobStatus.FAILED
            job.error_message = "Baking failed. See logs."
            
    except Exception as e:
        print(f"Job failed with exception: {e}")
        job.status = JobStatus.FAILED
        job.error_message = str(e)
    
    job.ended_at = datetime.utcnow()
    db.commit()
    db.close()
    print(f"Job {job_uid} finished with status {job.status}")

if __name__ == "__main__":
    from datetime import datetime # Import here to avoid circular or early import issues if any
    
    print("Worker starting...")
    conn = redis.from_url(REDIS_URL)
    with Connection(conn):
        worker = Worker(map(Queue, ['default']))
        worker.work()
