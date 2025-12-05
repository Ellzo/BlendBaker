# BlendBaker: Blender Baking-as-a-Service

**BlendBaker** is a web-based service that automates the process of "baking" 3D assets. You upload a `.blend` file, our headless workers process it using Blender, and you get back optimized textures and 3D models viewable directly in the browser.

## Motivation
Baking textures and models can be time-consuming and computationally expensive. BlendBaker offloads this task to a remote worker queue, allowing artists to continue working while their assets are processed. It also provides an immediate web-based preview of the results.

## Who is this for?
- **3D Artists** who want to automate their baking pipeline.
- **Game Developers** needing to batch-process assets for engines.
- **Studios** looking for a scalable, shared baking infrastructure.

## Architecture
The project consists of four main components:
1.  **FastAPI Backend**: Manages file uploads, job queues, and metadata (SQLite).
2.  **Redis Queue**: Buffers jobs for the workers.
3.  **Blender Worker**: Python workers utilizing headless Blender to execute the baking logic.
4.  **React Frontend**: A clean UI to upload files, monitor status, and preview results using Three.js.

## Quickstart (Local Dev)

### Prerequisites
- Python 3.9+
- Node.js 16+
- Docker & Docker Compose (optional but recommended for full stack)
- Blender 3.6+ (installed and in PATH if running worker locally without Docker)

### Running with Docker Compose
```bash
docker-compose up --build
```
Access the frontend at `http://localhost:3000` and API at `http://localhost:8000`.

### Running Locally (Manual)
1.  **Backend**:
    ```bash
    cd backend
    pip install -r requirements.txt
    uvicorn app.main:app --reload
    ```
2.  **Worker**:
    ```bash
    cd worker
    python worker.py
    ```
3.  **Frontend**:
    ```bash
    cd frontend
    npm install
    npm run dev
    ```

## Development Workflow
We use `plan.md` to track our development progress. A helper script `devflow.py` is provided to manage step statuses.

- **List steps**: `python devflow.py list-steps`
- **Mark step tested**: `python devflow.py mark-tested <step-id>`

## API Reference
- `POST /upload`: Upload a `.blend` file. Returns `{ "job_id": "..." }`.
- `GET /jobs`: list all jobs.
- `GET /jobs/{job_id}`: Get status and result URLs for a job.
- `GET /health`: Health check.

## License
MIT
