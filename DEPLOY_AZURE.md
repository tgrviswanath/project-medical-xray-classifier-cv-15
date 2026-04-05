# Azure Deployment Guide — Project CV-15 Medical X-Ray Classifier

---

## Azure Services for Medical X-Ray Classification

> **Important:** This project is for demo/research purposes only — not for clinical use.

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Azure Custom Vision**              | Train custom X-ray classifier on your labelled chest X-ray dataset           | Replace your ResNet18 fine-tuning pipeline         |
| **Azure Health Data Services**       | HIPAA-compliant medical image storage and DICOM support                      | When you need compliant medical image management   |
| **Azure OpenAI Vision**              | GPT-4V for X-ray analysis and report generation via prompt                   | When you need AI-assisted radiology reporting      |

> **Azure Custom Vision** trained on your X-ray dataset is the direct replacement for your ResNet18 fine-tuning pipeline. For production medical use, consider **Azure Health Data Services** for HIPAA compliance.

### 2. Host Your Own Model (Keep Current Stack)

| Service                        | What it does                                                        | When to use                                           |
|--------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Container Apps**       | Run your 3 Docker containers (frontend, backend, cv-service)        | Best match for your current microservice architecture |
| **Azure Container Registry**   | Store your Docker images                                            | Used with Container Apps or AKS                       |

### 3. Train and Manage Your Model

| Service                        | What it does                                                              | When to use                                           |
|--------------------------------|---------------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Custom Vision**        | Train custom image classifier via UI — no code needed                     | Quick custom classifier without ML expertise          |
| **Azure Machine Learning**     | Fine-tune ResNet18 on X-ray dataset, track experiments, deploy endpoints  | Full ML pipeline for medical image classification     |

### 4. Frontend Hosting

| Service                   | What it does                                                               |
|---------------------------|----------------------------------------------------------------------------|
| **Azure Static Web Apps** | Host your React frontend — free tier available, auto CI/CD from GitHub     |

### 5. Supporting Services

| Service                       | Purpose                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Azure Health Data Services**| HIPAA-compliant medical image storage and DICOM support                  |
| **Azure Blob Storage**        | Store X-ray dataset and model weights                                    |
| **Azure Key Vault**           | Store API keys and connection strings instead of .env files              |
| **Azure Monitor + App Insights** | Track classification latency, confidence distributions, request volume|

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Azure Static Web Apps — React Frontend                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Azure Container Apps — Backend (FastAPI :8000)             │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Container Apps    │    │ Azure Custom Vision                │
│ CV Service :8001  │    │ Trained on X-ray dataset           │
│ PyTorch ResNet18  │    │ No GPU training needed             │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
az login
az group create --name rg-xray-classifier --location uksouth
az extension add --name containerapp --upgrade
```

---

## Step 1 — Create Container Registry and Push Images

```bash
az acr create --resource-group rg-xray-classifier --name xrayclsacr --sku Basic --admin-enabled true
az acr login --name xrayclsacr
ACR=xrayclsacr.azurecr.io
docker build -f docker/Dockerfile.cv-service -t $ACR/cv-service:latest ./cv-service
docker push $ACR/cv-service:latest
docker build -f docker/Dockerfile.backend -t $ACR/backend:latest ./backend
docker push $ACR/backend:latest
```

---

## Step 2 — Upload Model to Blob Storage

```bash
az storage account create --name xrayclsmodels --resource-group rg-xray-classifier --sku Standard_LRS
az storage container create --name models --account-name xrayclsmodels
az storage blob upload --account-name xrayclsmodels --container-name models \
  --name xray_resnet.pth --file cv-service/models/xray_resnet.pth
```

---

## Step 3 — Deploy Container Apps

```bash
az containerapp env create --name xraycls-env --resource-group rg-xray-classifier --location uksouth

az containerapp create \
  --name cv-service --resource-group rg-xray-classifier \
  --environment xraycls-env --image $ACR/cv-service:latest \
  --registry-server $ACR --target-port 8001 --ingress internal \
  --min-replicas 1 --max-replicas 3 --cpu 1 --memory 2.0Gi

az containerapp create \
  --name backend --resource-group rg-xray-classifier \
  --environment xraycls-env --image $ACR/backend:latest \
  --registry-server $ACR --target-port 8000 --ingress external \
  --min-replicas 1 --max-replicas 5 --cpu 0.5 --memory 1.0Gi \
  --env-vars CV_SERVICE_URL=http://cv-service:8001
```

---

## Option B — Use Azure Custom Vision

```python
from azure.cognitiveservices.vision.customvision.prediction import CustomVisionPredictionClient
from msrest.authentication import ApiKeyCredentials

credentials = ApiKeyCredentials(in_headers={"Prediction-key": os.getenv("CUSTOM_VISION_KEY")})
predictor = CustomVisionPredictionClient(os.getenv("CUSTOM_VISION_ENDPOINT"), credentials)

def classify_xray(image_bytes: bytes) -> dict:
    result = predictor.classify_image(
        project_id=os.getenv("CUSTOM_VISION_PROJECT_ID"),
        published_name="production",
        image_data=image_bytes
    )
    top = result.predictions[0]
    return {
        "label": top.tag_name,
        "confidence": round(top.probability * 100, 2),
        "top3": [{"label": p.tag_name, "confidence": round(p.probability * 100, 2)} for p in result.predictions[:3]],
        "disclaimer": "For research purposes only — not for clinical use"
    }
```

---

## Estimated Monthly Cost

| Service                  | Tier      | Est. Cost         |
|--------------------------|-----------|-------------------|
| Container Apps (backend) | 0.5 vCPU  | ~$10–15/month     |
| Container Apps (cv-svc)  | 1 vCPU    | ~$15–20/month     |
| Container Registry       | Basic     | ~$5/month         |
| Static Web Apps          | Free      | $0                |
| Azure Custom Vision      | S0 tier   | Pay per prediction|
| **Total (Option A)**     |           | **~$30–40/month** |
| **Total (Option B)**     |           | **~$15–25/month** |

For exact estimates → https://calculator.azure.com

---

## Teardown

```bash
az group delete --name rg-xray-classifier --yes --no-wait
```
