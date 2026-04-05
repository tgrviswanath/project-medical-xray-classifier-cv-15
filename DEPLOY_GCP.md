# GCP Deployment Guide — Project CV-15 Medical X-Ray Classifier

---

## GCP Services for Medical X-Ray Classification

> **Important:** This project is for demo/research purposes only — not for clinical use.

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Vertex AI AutoML Vision**          | Train custom X-ray classifier on your labelled chest X-ray dataset           | Replace your ResNet18 fine-tuning pipeline         |
| **Cloud Healthcare API**             | HIPAA-compliant medical image storage and DICOM support                      | When you need compliant medical image management   |
| **Vertex AI Gemini Vision**          | Gemini Pro Vision for X-ray analysis and report generation via prompt        | When you need AI-assisted radiology reporting      |

> **Vertex AI AutoML Vision** trained on your X-ray dataset is the direct replacement for your ResNet18 fine-tuning pipeline. For production medical use, consider **Cloud Healthcare API** for HIPAA compliance.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Cloud Run**              | Run backend + cv-service containers — serverless, scales to zero    | Best match for your current microservice architecture |
| **Artifact Registry**      | Store your Docker images                                            | Used with Cloud Run or GKE                            |

### 3. Frontend Hosting

| Service                    | What it does                                                              |
|----------------------------|---------------------------------------------------------------------------| 
| **Firebase Hosting**       | Host your React frontend — free tier, auto CI/CD from GitHub              |

### 4. Supporting Services

| Service                        | Purpose                                                                   |
|--------------------------------|---------------------------------------------------------------------------|
| **Cloud Healthcare API**       | HIPAA-compliant medical image storage and DICOM support                   |
| **Cloud Storage**              | Store X-ray dataset and model weights                                     |
| **Secret Manager**             | Store API keys and connection strings instead of .env files               |
| **Cloud Monitoring + Logging** | Track classification latency, confidence distributions, request volume    |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Firebase Hosting — React Frontend                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Cloud Run — Backend (FastAPI :8000)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal HTTPS
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Cloud Run         │    │ Vertex AI AutoML Vision            │
│ CV Service :8001  │    │ Trained on X-ray dataset           │
│ PyTorch ResNet18  │    │ No GPU training needed             │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
gcloud auth login
gcloud projects create xraycls-cv-project --name="Medical X-Ray Classifier"
gcloud config set project xraycls-cv-project
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com aiplatform.googleapis.com \
  storage.googleapis.com cloudbuild.googleapis.com
```

---

## Step 1 — Create Artifact Registry and Push Images

```bash
GCP_REGION=europe-west2
gcloud artifacts repositories create xraycls-repo \
  --repository-format=docker --location=$GCP_REGION
gcloud auth configure-docker $GCP_REGION-docker.pkg.dev
AR=$GCP_REGION-docker.pkg.dev/xraycls-cv-project/xraycls-repo
docker build -f docker/Dockerfile.cv-service -t $AR/cv-service:latest ./cv-service
docker push $AR/cv-service:latest
docker build -f docker/Dockerfile.backend -t $AR/backend:latest ./backend
docker push $AR/backend:latest
```

---

## Step 2 — Upload Model to Cloud Storage

```bash
gsutil mb -l $GCP_REGION gs://xraycls-models-xraycls-cv-project
gsutil cp cv-service/models/xray_resnet.pth gs://xraycls-models-xraycls-cv-project/models/
```

---

## Step 3 — Deploy to Cloud Run

```bash
gcloud run deploy cv-service \
  --image $AR/cv-service:latest --region $GCP_REGION \
  --port 8001 --no-allow-unauthenticated \
  --min-instances 1 --max-instances 3 --memory 2Gi --cpu 1

CV_URL=$(gcloud run services describe cv-service --region $GCP_REGION --format "value(status.url)")

gcloud run deploy backend \
  --image $AR/backend:latest --region $GCP_REGION \
  --port 8000 --allow-unauthenticated \
  --min-instances 1 --max-instances 5 --memory 1Gi --cpu 1 \
  --set-env-vars CV_SERVICE_URL=$CV_URL
```

---

## Option B — Use Vertex AI AutoML Vision

```python
from google.cloud import aiplatform
import base64

aiplatform.init(project="xraycls-cv-project", location="europe-west2")
endpoint = aiplatform.Endpoint("projects/xraycls-cv-project/locations/europe-west2/endpoints/<endpoint-id>")

def classify_xray(image_bytes: bytes) -> dict:
    instances = [{"content": base64.b64encode(image_bytes).decode()}]
    prediction = endpoint.predict(instances=instances)
    result = prediction.predictions[0]
    labels = result.get("displayNames", [])
    confidences = result.get("confidences", [])
    if not labels:
        return {"label": "unknown", "confidence": 0}
    top_idx = confidences.index(max(confidences))
    return {
        "label": labels[top_idx],
        "confidence": round(confidences[top_idx] * 100, 2),
        "top3": [{"label": labels[i], "confidence": round(confidences[i] * 100, 2)} for i in range(min(3, len(labels)))],
        "disclaimer": "For research purposes only — not for clinical use"
    }
```

---

## Estimated Monthly Cost

| Service                    | Tier                  | Est. Cost          |
|----------------------------|-----------------------|--------------------|
| Cloud Run (backend)        | 1 vCPU / 1 GB         | ~$10–15/month      |
| Cloud Run (cv-service)     | 1 vCPU / 2 GB         | ~$12–18/month      |
| Artifact Registry          | Storage               | ~$1–2/month        |
| Firebase Hosting           | Free tier             | $0                 |
| Cloud Storage (models)     | Standard              | ~$1/month          |
| Vertex AI AutoML           | Pay per node hour     | Pay per use        |
| **Total (Option A)**       |                       | **~$24–36/month**  |
| **Total (Option B)**       |                       | **~$12–18/month + training cost** |

For exact estimates → https://cloud.google.com/products/calculator

---

## Teardown

```bash
gcloud run services delete backend --region $GCP_REGION --quiet
gcloud run services delete cv-service --region $GCP_REGION --quiet
gcloud artifacts repositories delete xraycls-repo --location=$GCP_REGION --quiet
gsutil rm -r gs://xraycls-models-xraycls-cv-project
gcloud projects delete xraycls-cv-project
```
