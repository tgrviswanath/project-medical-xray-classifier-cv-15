from fastapi.testclient import TestClient
from unittest.mock import patch
from PIL import Image
import io, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../cv-service"))
from app.main import app

client = TestClient(app)

def _img():
    buf = io.BytesIO()
    Image.new("L", (256, 256), 128).save(buf, format="JPEG")
    return buf.getvalue()

MOCK_RESULT = {"finding": "Normal", "top_condition": "Normal", "confidence": 70.0,
               "condition_scores": {"Normal": 70.0}, "image_width": 256, "image_height": 256}

def test_health():
    assert client.get("/health").status_code == 200

def test_classify_mocked():
    with patch("app.core.classifier.classify", return_value=MOCK_RESULT):
        r = client.post("/api/v1/cv/classify", files={"file": ("xray.jpg", _img(), "image/jpeg")})
    assert r.status_code == 200
    assert "finding" in r.json()

def test_unsupported_format():
    r = client.post("/api/v1/cv/classify", files={"file": ("t.gif", b"GIF89a", "image/gif")})
    assert r.status_code == 400

def test_empty_file():
    r = client.post("/api/v1/cv/classify", files={"file": ("t.jpg", b"", "image/jpeg")})
    assert r.status_code == 400
