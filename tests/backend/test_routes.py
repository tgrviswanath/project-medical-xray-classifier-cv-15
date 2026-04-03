from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from PIL import Image
import io, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))
from app.main import app

client = TestClient(app)

def _img():
    buf = io.BytesIO()
    Image.new("L", (256, 256), 128).save(buf, format="JPEG")
    return buf.getvalue()

MOCK = {"finding": "Normal", "top_condition": "Normal", "confidence": 72.5,
        "condition_scores": {"Normal": 72.5, "Pneumonia": 15.0}, "image_width": 256, "image_height": 256}

def test_health():
    assert client.get("/health").status_code == 200

def test_classify():
    with patch("app.api.routes.classify_xray", new=AsyncMock(return_value=MOCK)):
        r = client.post("/api/v1/classify", files={"file": ("xray.jpg", _img(), "image/jpeg")})
    assert r.status_code == 200
    assert r.json()["finding"] == "Normal"

def test_503():
    import httpx
    with patch("app.api.routes.classify_xray", new=AsyncMock(side_effect=httpx.ConnectError("x"))):
        r = client.post("/api/v1/classify", files={"file": ("xray.jpg", _img(), "image/jpeg")})
    assert r.status_code == 503
