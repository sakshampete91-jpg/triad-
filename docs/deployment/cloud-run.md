# Cloud Run Production Deployment Guide — TRIAD

## 1. Architecture Overview
TRIAD deploys as a **single production container** on **Google Cloud Run** (`asia-south1`, service name `triad`):
- **Stage 1 (`node:22-alpine`):** Builds the React + TypeScript + Vite SPA into `frontend/dist`.
- **Stage 2 (`python:3.12-slim`):** Runs FastAPI + Uvicorn as a non-root user (`triad`) on `0.0.0.0:$PORT`, serving:
  - Built static SPA (`/` and `/assets/*`) on the same origin
  - Versioned API & POST SSE stream (`/api/v1/plans`, `/api/v1/plans/stream`)
  - Health probes (`/healthz`, `/readyz`, `/api/v1/health`, `/api/v1/ready`)
- **Backend-only Gemini access:** `GEMINI_API_KEY` is injected exclusively into the backend container from **Google Cloud Secret Manager**.

---

## 2. Required Google Cloud APIs
Verify billing is active on your target Google Cloud project, then enable only the required APIs:

```bash
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com
```

---

## 3. Environment Configuration & Secret Manager Setup

### Create a dedicated least-privilege runtime service account
```bash
PROJECT_ID="$(gcloud config get-value project)"
gcloud iam service-accounts create triad-runtime \
  --display-name="TRIAD Cloud Run Runtime"
```

### Create the secret securely (never pass the key in Git or command history literals)
Option A — Create in Google Cloud Console (**Security -> Secret Manager -> Create Secret** named `gemini-api-key`), or Option B — upload from a temporary local secret file outside Git and shred it afterward:

```bash
gcloud secrets create gemini-api-key --replication-policy="automatic"
# Add version interactively from a protected local file (never commit):
gcloud secrets versions add gemini-api-key --data-file=/path/to/local-key.txt
```

### Grant least-privilege secret access (scoped to this secret only)
```bash
gcloud secrets add-iam-policy-binding gemini-api-key \
  --member="serviceAccount:triad-runtime@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

Runtime environment variables (non-secret):
- `ENVIRONMENT=production`
- `GEMINI_MODEL=gemini-3.6-flash`
- `GEMINI_TIMEOUT_SECONDS=75`
- `MAX_CONCURRENT_RUNS=4`
- `LOG_LEVEL=INFO`

---

## 4. Artifact Registry & Immutable Docker Build
Create an Artifact Registry Docker repository once:

```bash
gcloud artifacts repositories create triad-repo \
  --repository-format=docker \
  --location=asia-south1 \
  --description="TRIAD container images"
```

Build and push using an immutable Git commit SHA tag:

```bash
PROJECT_ID="$(gcloud config get-value project)"
COMMIT_SHA="$(git rev-parse --short HEAD)"
IMAGE="asia-south1-docker.pkg.dev/${PROJECT_ID}/triad-repo/triad:${COMMIT_SHA}"

docker build -t "${IMAGE}" .
docker push "${IMAGE}"
```
*(Or build remotely with `gcloud builds submit --tag "${IMAGE}" .` if local Docker is not installed.)*

---

## 5. Deploy to Google Cloud Run

```bash
gcloud run deploy triad \
  --image "${IMAGE}" \
  --region asia-south1 \
  --service-account "triad-runtime@${PROJECT_ID}.iam.gserviceaccount.com" \
  --allow-unauthenticated \
  --port 8080 \
  --cpu 1 \
  --memory 512Mi \
  --concurrency 20 \
  --timeout 300 \
  --min-instances 0 \
  --max-instances 3 \
  --set-env-vars "ENVIRONMENT=production,GEMINI_MODEL=gemini-3.6-flash,GEMINI_TIMEOUT_SECONDS=75,MAX_CONCURRENT_RUNS=4,LOG_LEVEL=INFO" \
  --set-secrets "GEMINI_API_KEY=gemini-api-key:latest"
```

### Health-Check Endpoints
- `/healthz` (liveness) -> returns `{"status": "ok", "service": "triad-backend", "version": "1.0.0"}`
- `/readyz` (readiness) -> verifies backend configuration readiness without disclosing secrets (`200` ready, `503` degraded)

---

## 6. Testing the Live Application

```bash
SERVICE_URL="$(gcloud run services describe triad --region asia-south1 --format='value(status.url)')"
curl -fsS "${SERVICE_URL}/healthz"
curl -fsS "${SERVICE_URL}/readyz"
```

Open `${SERVICE_URL}` in your browser and run a synthetic event test (for example: `College AI Workshop`, budget `75000`, guests `120`, future date) while inspecting Network DevTools (`POST /api/v1/plans/stream` -> HTTP `200`, `text/event-stream`, zero `AIza` keys in bundles or responses).

---

## 7. Updating & Rolling Back
- **Update:** Build/tag a new `${COMMIT_SHA}` image and re-run `gcloud run deploy triad --image "${IMAGE}" ...`.
- **Rollback:** List revisions (`gcloud run revisions list --service triad --region asia-south1`) and route 100% traffic to the previous healthy revision (`gcloud run services update-traffic triad --region asia-south1 --to-revisions PREVIOUS_REV=100`).

---

## 8. Troubleshooting
- **`503` on `/readyz`:** Verify `gemini-api-key:latest` exists in Secret Manager and `triad-runtime` holds `roles/secretmanager.secretAccessor` on that secret.
- **SSE timeout / broken stream:** Confirm Cloud Run `--timeout 300` and Uvicorn `--timeout-keep-alive 75` are active and no proxy buffers `text/event-stream`.
- **Gemini `400` / `429`:** Verify `GEMINI_MODEL=gemini-3.6-flash` and API quota limits in Google AI Studio / Google Cloud Console.

---

## 9. Cost Considerations & Rate-Limiting Scope
- `--min-instances 0` avoids idle compute charges when no requests are active (with cold-start latency on first request), while `--max-instances 3` caps horizontal scaling cost. These settings do **not** guarantee zero cost: Cloud Run request/CPU-memory time, Cloud Build minutes, Artifact Registry image storage, and Gemini API token usage still incur charges according to Google Cloud pricing.
- Container-level `asyncio.Semaphore(MAX_CONCURRENT_RUNS)` protects single-instance memory/concurrency only; global multi-instance throttling requires Cloud Load Balancing + Google Cloud Armor rate-limiting policies.
