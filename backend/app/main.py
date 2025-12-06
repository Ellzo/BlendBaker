from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from .api import endpoints
from .db import engine, Base
import os

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="BlendBaker API")

# Mount static for outputs
# We map /static/outputs to the storage/outputs directory
STORAGE_ROOT = os.environ.get("STORAGE_ROOT", "storage")
OUTPUT_DIR = os.path.join(STORAGE_ROOT, "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

app.mount("/static/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")

app.include_router(endpoints.router, prefix="", tags=["jobs"])
