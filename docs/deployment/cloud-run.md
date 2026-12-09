# Cloud Run Production Deployment Guide

TRIAD packages the built React SPA (`frontend/dist`) and FastAPI backend inside a single non-root container (`Dockerfile`) targeting **Google Cloud Run**.

## 1. Prerequisites
- Google Cloud CLI (`gcloud`) installed and authenticated (`gcloud auth login`).
- Active Google Cloud billing project selected (`gcloud config set project YOUR_PROJECT_ID`).
- Required APIs enabled:
  - `run.googleapis.com`
  - `artifactregistry.googleapis.com`
  - `cloudbuild.googleapis.com`
  - `secretmanager.googleapis.com`

## 2. Store `GEMINI_API_KEY` in Secret Manager
Never pass `GEMINI_API_KEY` inside a `Dockerfile`, `.env` baked into the image, or GitHub commits.

```bash
printf '%s' 'YOUR_REAL_GEMINI_API_KEY' | gcloud secrets create gemini-api-key --data-file=-
```

Grant the Cloud Run runtime service account least-privilege access (`roles/secretmanager.secretAccessor`) to only that secret:

```bash
gcloud secrets add-iam-policy-binding gemini-api-key \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

## 3. Build & Deploy to Cloud Run
```bash
gcloud run deploy triad-command-center \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --concurrency 20 \
  --max-instances 5 \
  --memory 512Mi \
  --set-env-vars "ENVIRONMENT=production,GEMINI_MODEL=gemini-3.6-flash,MAX_CONCURRENT_RUNS=4" \
  --set-secrets "GEMINI_API_KEY=gemini-api-key:latest"
```

## 4. Rate Limiting & Abuse Note
In-container `asyncio.Semaphore(MAX_CONCURRENT_RUNS)` protects each instance from memory/timeout saturation, **not** across multiple scaled instances globally. For multi-instance rate limiting in production, place Cloud Run behind Cloud Load Balancing + Google Cloud Armor rate-based policies and configure `--max-instances` + Cloud Billing budget alerts.
