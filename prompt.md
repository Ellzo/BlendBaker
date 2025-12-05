You are an AI developer/copilot. Your job is to **implement the full "Blender Baking-as-a-Service (Web)" project** from scratch. Work sequentially and iteratively: implement the next smallest step that produces a working artifact, then stop and ask the human to test it, and *only after the human confirms the step is OK* provide/implement the next step. While developing, maintain and update a single repository file `plan.md` that lists phases, step-by-step tasks, and the current status for each step. The repository will be version-controlled (git). Your outputs and code should be production-quality, well-structured, and well-documented.

Important behaviour rules (must be followed exactly):

1. **Plan file**: Create `plan.md` at repository root. It must contain:

   * Project summary (1–2 lines).
   * Clear breakdown into phases (MVP, Features, Polish), sub-steps for each phase, acceptance criteria for each step, and current `status` for each step. Use statuses: `not started`, `in progress`, `done`, `awaiting test`, `blocked`.
   * A changelog section that the tooling can update.
2. **Workflow rule**: For each step you implement:

   * Update `plan.md` to set that step's status to `in progress` and add a short note of what you will implement.
   * Implement the code/files for that step.
   * Run any local tests or dev server you can run programmatically.
   * Update `plan.md` to `awaiting test` and include precise manual test instructions for the user (commands & expected outputs).
   * Do **not** proceed to the next step until the user tells you "step X tested OK" (the user will do that manually in chat). You must implement a simple helper script `devflow.py` (or `manage.py`) to allow the user to mark a step tested from the command line; the script should update the `plan.md` appropriately when run with `mark-tested <step-id>`.
3. **Docs & README**: Add a human-sounding README and documentation. The README should explain purpose, motivation, quickstart, project architecture, and how each feature benefits a user. Do *not* use AI-sounding disclaimers; write the docs like an engineer writing for a portfolio and for other engineers.
4. **Check the user's existing script**: There is a file `draft_renderer.py` in the repo root (the user will have it). You don't have to use it, but you can checki it for inspiration or for the initial worker bake function for the MVP. It should be replaced and extended later anyway.
5. **Tech stack (recommended and required choices)**:

   * Backend API: **FastAPI** (Python) with Uvicorn. Provide a RESTful API with JSON responses.
   * Queue: **Redis** + **RQ** (or **Celery**). If you pick Celery, include Redis broker and set sensible defaults. Keep the queue simple to implement and easy to run locally with Docker Compose.
   * Worker: Python worker(s) that run headless Blender via Blender's CLI and a small Blender Python script. Use official `blender` Docker image for Dockerization.
   * Database: **SQLite** for job metadata (job id, status, timestamps, output paths); use SQLAlchemy + pydantic models.
   * Frontend: **React** (Vite) + **TypeScript** + **three.js** for preview. Keep UI minimal but polished. Provide a simple upload form, job list (status), and a three.js viewer for the baked output.
   * Containerization: `docker-compose.yml` to run `api`, `redis`, `worker`, `frontend` locally. Use a `blender` service or run Blender inside `worker` container using official blender image as base.
   * Authentication: none required for MVP (public demo). Provide placeholders for API keys if desired.
6. **MVP minimum features** (first things to implement, in this order):

   * 0. Repo skeleton + `plan.md` + `README.md`.
   * 1. Backend FastAPI app with endpoints:

     * `POST /upload` to upload `.blend` file (accept `multipart/form-data`), store it to `storage/uploads/<job_id>/scene.blend`, create a job row in SQLite with status `queued`, and enqueue a worker job.
     * `GET /jobs` to list jobs and their statuses.
     * `GET /jobs/{job_id}` to get job details including preview asset URLs (if available).
     * `GET /health` returns 200.
   * 2. Simple worker that consumes jobs and runs a **simple bake/render** using the user's `draft_renderer.py`. The worker must:

     * Pull job info from DB.
     * Run `python draft_renderer.py --input storage/uploads/<job_id>/scene.blend --output storage/outputs/<job_id>/` (design CLI args in draft_renderer if needed).
     * Save outputs (textures + glTF or OBJ) to `storage/outputs/<job_id>/`.
     * Update job status in DB to `processing` → `done` (or `failed`).
   * 3. Minimal frontend with:

     * Upload form (send to `POST /upload`).
     * Jobs page showing job statuses.
     * For `done` job: a three.js viewer that loads the baked glTF/GLB/OBJ + textures and allows switching maps (baseColor, normal, roughness) and toggling environment lighting. This can be minimal but working.
   * 4. Docker Compose that runs `api`, `redis`, `worker`, `frontend` for local dev.
7. **Acceptance criteria for MVP**:

   * Upload a `.blend` file through the frontend or via `curl` → `POST /upload` returns `job_id`.
   * Worker picks job, launches draft_renderer, produces at least a textured mesh (glTF/glb or OBJ + PNG maps) in `storage/outputs/<job_id>/`.
   * Frontend can preview the produced output via three.js viewer.
   * `plan.md` correctly reflects step statuses and contains instructions to test each step.
8. **Beyond-MVP features** (implement later in separate phases):

   * Per-object / per-UDIM parallel baking and a scheduler.
   * Node-graph inspector (parse Blender file, list materials & nodes).
   * Cost/time estimator before running bake.
   * LOD generation and GLTF/USZ export for AR.
   * Public REST API for programmatic baking (with api key support).
   * WebSockets/SSE for live job progress updates.
   * A small web-based node-graph visualization.
   * Benchmarking and basic load testing.
     Implement as optional phases; record them in `plan.md`.
9. **Developer experience & tools**:

   * Provide `Makefile` or `scripts/` with common commands: `start:dev`, `start:compose`, `worker:run`, `frontend:dev`, `migrate`, `create-db`.
   * Provide `devflow.py` CLI with subcommands: `list-steps`, `start-step <id>`, `mark-tested <id>`, `update-plan "note"`. This script should update `plan.md` when a step moves statuses and print next manual testing instructions.
   * Provide unit tests for API endpoints (pytest + httpx testclient) for at least `GET /health` and `POST /upload` (mocking file save).
   * Provide a minimal GitHub Actions workflow `ci.yml` that runs lint (flake8/ruff), pytest, and builds frontend.
10. **Implementation details** (be explicit so copilot can generate runnable code):

    * Project layout (example):

      ```
      / (repo root)
      ├─ plan.md
      ├─ README.md
      ├─ draft_renderer.py   # (provided by user) used in MVP
      ├─ backend/
      │  ├─ app/
      │  │  ├─ main.py
      │  │  ├─ api/
      │  │  │  ├─ endpoints.py
      │  │  ├─ models.py
      │  │  ├─ db.py
      │  │  ├─ schemas.py
      │  │  ├─ worker.py
      │  ├─ requirements.txt
      │  ├─ Dockerfile
      ├─ worker/
      │  ├─ worker.py
      │  ├─ blender_scripts/
      │  │  ├─ bake.py     # uses Blender Python API when executed inside Blender
      │  ├─ Dockerfile     # based on official blender image or python + blender
      ├─ frontend/
      │  ├─ package.json
      │  ├─ src/
      │  │  ├─ App.tsx
      │  │  ├─ components/
      │  │  │  ├─ UploadForm.tsx
      │  │  │  ├─ JobsList.tsx
      │  │  │  ├─ Viewer.tsx
      ├─ docker-compose.yml
      ├─ Makefile
      ├─ devflow.py
      ├─ tests/
      └─ ...
      ```
    * For the worker: provide two execution methods:

      * **fast dev path**: run worker in Python environment that imports `draft_renderer.py` (so it can run locally without Blender for quick iteration).
      * **blender path**: run headless Blender command-line to execute `blender_scripts/bake.py` for proper bakes. The `bake.py` should be minimal, documented, and accept CLI args (input .blend, output dir, bake options).
    * `draft_renderer.py` compatibility: detect and call a function `render(input_path, output_dir)` if present, else fallback to invoking a CLI within `draft_renderer.py`. Document the expected minimal API in README so user can adapt their file.
    * Job lifecycle: `queued` → `processing` (with `started_at`) → `done` (with `ended_at`) or `failed` (with `error_msg`). Save logs `storage/logs/<job_id>.log`.
    * Expose static files: serve produced outputs under `/static/outputs/<job_id>/` via FastAPI (or from a simple file server in frontend dev).
11. **Frontend details**:

    * Three.js viewer loads GLB/gltf if present; fallback to OBJ+textures.
    * Viewer UI:

      * basic orbit controls
      * dropdown to switch displayed map (baseColor, normal, roughness, AO)
      * toggle environment (HDRI) intensity slider
      * a small "before/after" slider if feasible (compare unbaked vs baked, or original vs baked)
    * Keep UI minimal and clean — the portfolio value is in engineering, not in elaborate design.
12. **README & docs guidance**:

    * Write README with sections: project summary, motivation, who it’s for, quickstart (local dev using Docker Compose), architecture diagram (ASCII or mermaid), API reference (endpoints and sample requests), how to extend, and license.
    * Write documentation for `plan.md` workflow and `devflow.py` usage and explain how the user should test each step.
    * Make docs sound natural and human — do not use phrases like "As an AI" or "generated by AI", and avoid generic AI disclaimers. Use first-person plural ("We") or second person as appropriate.
13. **Testing and manual verification**:

    * After finishing each step, create precise manual test instructions in `plan.md` and in the CLI output. E.g.:

      ```
      # To test upload endpoint:
      curl -F "file=@tests/scene.blend" http://localhost:8000/upload
      Expected: JSON with job_id and status=queued
      ```
    * Provide `example_blend/` synthetic sample or instruct how to get a tiny sample .blend (or generate a trivial glTF if user cannot provide).
14. **Code quality**:

    * Type hints, docstrings, small comments.
    * Lintable and with `requirements.txt` or `poetry` lock.
    * Keep secrets out of the repo.
15. **Deliverables**:

    * A completed initial commit with all files for MVP, `plan.md` showing status of implemented tasks (`in progress` or `awaiting test` as appropriate), `README.md`, `docker-compose.yml`, `Makefile`/`scripts`, `devflow.py`, backend, worker, and frontend code.
    * Unit tests for the basic endpoints.
    * Instructions to run locally via `docker-compose up --build` and via local dev (without Docker).
    * A short `examples/` folder with sample `curl` commands and how to open the viewer.

---

### Extra instructions on writing the `plan.md`:

* Use an easy-to-parse format. Include a small unique `step-id` for each step, e.g. `MVP-1-upload`, `MVP-2-worker`, etc.
* Each step entry must include:

  * `step-id`
  * `title`
  * `description`
  * `status`
  * `owner` (set to `copilot` initially)
  * `tests` (a small numbered list of manual tests)
  * `notes` (optional)
* The `devflow.py` must be able to parse and update those fields to change `status` values.

---

### Final note to the assistant (Copilot):

* Begin by creating the repository skeleton and `plan.md` and `README.md` (phase: MVP). Mark first step `MVP-0-repo-skeleton` as `in progress`, commit files, then update `plan.md` to `awaiting test` with how the user should verify files exist (e.g., `ls` commands). After that, stop and ask the human to test the step. Do not continue with step MVP-1 until user confirms. Provide friendly, human test instructions and next-step explanation.
