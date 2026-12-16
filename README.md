<p align="center">
  <img src="assets/brand/quipu-mark-light.svg" alt="Quipu" width="96">
</p>

<h1 align="center">Quipu</h1>

<p align="center"><strong>Predictive Offline Knowledge Engine</strong> — an offline-first learning PWA that plans, downloads and verifies academic reading packs, backed by unsupervised ML, Q-Learning and an MLOps release gate.</p>

<p align="center">
  <a href="https://quipu-rouge.vercel.app"><strong>Open the app</strong></a> ·
  <a href="https://quipu-api.ambitiousbay-38f6af96.eastus.azurecontainerapps.io/api/health">API health</a> ·
  <a href="https://github.com/ForLess01/quipu/actions">Pipelines</a> ·
  <a href="reports/Quipu-Informe-Tecnico.pdf">Technical report (ES)</a> ·
  <a href="reports/Quipu-Presentacion.pdf">Slides (ES)</a>
</p>

Academic project for SIS320 (Machine Learning), Unit 2 — Universidad Nacional del Altiplano, Puno.

## Production

| Component | URL | Platform |
|---|---|---|
| PWA (frontend) | https://quipu-rouge.vercel.app | Vercel |
| API | https://quipu-api.ambitiousbay-38f6af96.eastus.azurecontainerapps.io | Azure Container Apps (`linux/amd64` image on GHCR) |
| Database | Supabase PostgreSQL, `sa-east-1` (private) | Supabase |

The PWA forwards `/api/*` to the API, so the browser only talks to one origin. The API scales to zero
to stay within the free grant: the first request after an idle period can take ~15 s.

Quick check:

```bash
curl https://quipu-api.ambitiousbay-38f6af96.eastus.azurecontainerapps.io/api/health
# {"status":"ok","db_ok":true,"active_release":"bootstrap-route-v1",...}
```

## What it does

- **Explore and plan** — search a curated catalog and get a download plan that fits a data budget (Q-Learning planner).
- **Guided routes** — next-article suggestions learned from Wikipedia navigation (Wikispeedia / Clickstream).
- **Offline reading** — packs are stored in IndexedDB and verified with SHA-256 before they are opened; free-text search and notes stay on the device.
- **Pending queue** — reading requests made offline are queued and downloaded explicitly when the device reconnects.
- **AI Inspector and Admin** — model transparency for students and a release console (`/admin`, protected by an admin key) for rollout and rollback.
- **Privacy by design** — telemetry is opt-in and off by default; no notes, free-text queries, GPS or IP are sent.

App routes: `/explore`, `/planner/:queryId`, `/library`, `/reader/:packId/:docId`, `/pending`, `/settings`, `/admin`.
Public API: `GET /api/health`, `GET /api/manifest/latest`, `POST /api/search`, `POST /api/pack/plan`, `POST /api/pack/download`, `GET /api/route/suggest`.

## Architecture

```mermaid
flowchart LR
  U["Phone / browser<br/>PWA + IndexedDB"] -->|HTTPS| V["Vercel<br/>static PWA"]
  V -->|"/api/* rewrite"| A["Azure Container Apps<br/>FastAPI + ML models"]
  A -->|"TLS verify-full<br/>least-privilege role"| S[("Supabase PostgreSQL<br/>registry, decisions, telemetry")]
  G["GitHub Actions"] -->|image by digest| R["GHCR"]
  R --> A
  G -->|prebuilt deploy| V
```

| Path | Contents |
|---|---|
| `frontend/` | React + TypeScript PWA (Vite, Workbox), Vitest and Playwright tests |
| `backend/` | FastAPI app, ML models, model registry, PostgreSQL/SQLite adapters, pytest suite, Dockerfile |
| `ml_pipelines/` | Feature Store build, snapshot builder, champion–challenger evaluation, initial champion bootstrap |
| `data/` | Feature Store, evaluation datasets and offline snapshots — sources and licenses in [`data/README.md`](data/README.md) |
| `.github/` | CI, delivery, continuous training and monitoring workflows plus their check scripts |

## Local development

Toolchain: **`pnpm`** for the frontend and **`uv`** for Python (Python 3.11). Do not use `npm`, `yarn` or bare `pip`.

```bash
# Backend (http://localhost:8000; uses SQLite when QUIPU_DATABASE_URL is unset)
cd backend
uv sync
uv run fastapi dev app/main.py
uv run pytest
uv run ruff check .

# Frontend (http://localhost:5173, proxies /api to the backend)
cd frontend
pnpm install
pnpm dev
pnpm test            # unit tests
pnpm e2e             # production build + Playwright offline E2E
```

Runtime settings use the `QUIPU_` prefix, for example `QUIPU_ENV`, `QUIPU_DATABASE_URL` and `QUIPU_ADMIN_KEY`.
Remote PostgreSQL connections must use `sslmode=verify-full`.

## CI/CD, continuous training and monitoring

| Workflow | Trigger | What it guarantees |
|---|---|---|
| `CI` | push / pull request | Backend tests against a real PostgreSQL service, frontend tests, offline Playwright E2E. `main` requires both checks. |
| `Production delivery` | green CI on `main` | Publishes the image to GHCR, updates the API by immutable digest, verifies the staged PWA, then promotes it; restores the previous API image or PWA if a check fails. |
| `Demo challenger evaluation` | weekly / manual | Trains a challenger in an isolated registry and applies the champion–challenger gate (paired bootstrap, McNemar); the champion only changes when the gate passes. |
| `Production monitoring` | every 6 hours / manual | Checks API health, database, PWA and release consistency within three seconds. |

## Operations

The course deliverables are in Spanish and built from LaTeX sources in [`reports/`](reports/):

- [`Quipu-Informe-Tecnico.pdf`](reports/Quipu-Informe-Tecnico.pdf): technical report for the IT team that maintains Quipu
  (tools, code organization, trained models, initial deployment, CI/CD/CT/monitoring flows, runbook and evidence).
- [`Quipu-Presentacion.pdf`](reports/Quipu-Presentacion.pdf) and [`Quipu-Notas-Orador.pdf`](reports/Quipu-Notas-Orador.pdf):
  slides and speaker notes for the 20-25 minute exposition.

Rebuild with `sh reports/informe/build.sh` (XeLaTeX) and `sh reports/presentacion/build.sh` (pdfLaTeX).

## Data and licenses

All datasets are used for academic, non-commercial research. Each source, its license and the
attribution are listed in [`data/README.md`](data/README.md); Creative Commons items were checked
against their source APIs before being included.
