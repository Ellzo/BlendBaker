# BlendBaker Project Plan

**Summary**: A "Baking-as-a-Service" web application that accepts Blender files, runs a headless Blender worker to bake textures/models, and displays the results in a web viewer.

## Phase 1: MVP

### MVP-0-repo-skeleton
- **Title**: Repository Skeleton & Workflow
- **Description**: Initialize the repository with `plan.md`, `README.md`, and `devflow.py` to manage the development workflow.
- **Status**: awaiting test
- **Owner**: copilot
- **Tests**:
  1. verify files exist: `ls -la plan.md README.md devflow.py`
  2. verify devflow works: `python3 devflow.py list-steps`
- **Notes**: Initial setup.

### MVP-1-backend-api
- **Title**: Backend FastAPI App
- **Description**: Create the FastAPI app with `/upload`, `/jobs`, and `/health` endpoints. Set up SQLite DB and Redis queue connection.
- **Status**: not started
- **Owner**: copilot
- **Tests**:
  1. `curl http://localhost:8000/health` returns 200.
  2. `curl -F "file=@test.blend" http://localhost:8000/upload` returns job_id.
- **Notes**: 

### MVP-2-worker
- **Title**: Simple Blender Worker
- **Description**: Implement the worker that picks up jobs, runs `draft_renderer.py` (or replacement), and updates job status.
- **Status**: not started
- **Owner**: copilot
- **Tests**:
  1. Submit job, verify worker logs pick it up.
  2. Verify output files appear in `storage/outputs/`.
- **Notes**: 

### MVP-3-frontend
- **Title**: Minimal React Frontend
- **Description**: React + Vite frontend with upload form, job list, and Three.js viewer.
- **Status**: not started
- **Owner**: copilot
- **Tests**:
  1. Open http://localhost:3000, see upload form.
  2. Upload file, see it appear in job list.
  3. Click finished job, see 3D viewer.
- **Notes**: 

### MVP-4-docker-compose
- **Title**: Docker Compose Setup
- **Description**: Containerize API, Worker, Frontend, and Redis.
- **Status**: not started
- **Owner**: copilot
- **Tests**:
  1. `docker-compose up --build` starts all services.
  2. Full flow test from browser vs localhost.
- **Notes**: 

## Phase 2: Features (Beyond MVP)

### FEAT-1-parallel-baking
- **Title**: Parallel Baking
- **Description**: Per-object or per-UDIM parallel baking.
- **Status**: not started
- **Owner**: copilot
- **Tests**: TBD
- **Notes**: 

### FEAT-2-node-inspector
- **Title**: Node Graph Inspector
- **Description**: Parse Blender file to list materials and nodes.
- **Status**: not started
- **Owner**: copilot
- **Tests**: TBD
- **Notes**: 

## Changelog
- **2023-10-27**: Initial plan creation.
