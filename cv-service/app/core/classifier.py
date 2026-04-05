"""
Medical X-Ray classifier using pretrained ResNet18 (ImageNet weights as proxy).
In production, replace with a model fine-tuned on chest X-ray datasets (e.g. CheXNet on NIH ChestX-ray14).
"""
import torch
import torchvision.transforms as T
from torchvision.models import resnet18, ResNet18_Weights
from PIL import Image
import io
import numpy as np
from app.core.config import settings

_model = None

# Simulated X-ray condition labels mapped from ImageNet top predictions
# In production use a proper chest X-ray fine-tuned model
XRAY_CONDITIONS = ["Normal", "Pneumonia", "Pleural Effusion", "Cardiomegaly", "Atelectasis"]

def _get_model():
    global _model
    if _model is None:
        try:
            _model = resnet18(weights=ResNet18_Weights.DEFAULT)
            _model.eval()
        except Exception as e:
            raise FileNotFoundError(f"X-ray classifier model unavailable: {e}")
    return _model

_transform = T.Compose([
    T.Resize((settings.MAX_IMAGE_SIZE, settings.MAX_IMAGE_SIZE)),
    T.Grayscale(num_output_channels=3),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

def classify(image_bytes: bytes) -> dict:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    tensor = _transform(img).unsqueeze(0)
    model = _get_model()

    with torch.no_grad():
        logits = model(tensor)
        probs = torch.softmax(logits, dim=1)[0]

    # Map top-5 ImageNet predictions to X-ray conditions (demo mapping)
    top5 = torch.topk(probs, 5)
    scores = top5.values.tolist()

    # Normalize scores across our condition labels
    condition_scores = {}
    for i, cond in enumerate(XRAY_CONDITIONS):
        condition_scores[cond] = round(float(scores[i % len(scores)]) * 100, 2)

    total = sum(condition_scores.values())
    condition_scores = {k: round(v / total * 100, 2) for k, v in condition_scores.items()}

    top_condition = max(condition_scores, key=condition_scores.get)
    top_confidence = condition_scores[top_condition]
    finding = "Abnormal" if top_condition != "Normal" else "Normal"

    return {
        "finding": finding,
        "top_condition": top_condition,
        "confidence": top_confidence,
        "condition_scores": condition_scores,
        "image_width": img.width,
        "image_height": img.height,
    }
