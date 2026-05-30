import sys
from pathlib import Path
import io

# Ensure the 'ocr intelligence' package directory is importable
ROOT = Path(__file__).resolve().parents[1] / "ocr intelligence"
sys.path.insert(0, str(ROOT))

from common import image_for_classification, normalize_for_json, primary_doc_type
from PIL import Image
import numpy as np


def create_jpeg_bytes():
    img = Image.new("RGB", (32, 32), color=(255, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def create_tiff_bytes():
    img = Image.new("RGB", (16, 16), color=(0, 255, 0))
    buf = io.BytesIO()
    img.save(buf, format="TIFF")
    return buf.getvalue()


def test_image_for_classification_jpeg():
    data = create_jpeg_bytes()
    img = image_for_classification(data, "test.jpg")
    assert img.mode == "RGB"


def test_image_for_classification_tiff():
    data = create_tiff_bytes()
    img = image_for_classification(data, "test.tiff")
    assert img.mode == "RGB"


def test_normalize_for_json_numpy():
    arr = np.array([1, 2, 3])
    out = normalize_for_json(arr)
    assert out == [1, 2, 3]


def test_primary_doc_type():
    records = [
        {"doc_final_type": "a", "confidence": 0.1},
        {"doc_final_type": "b", "confidence": 0.9},
    ]
    assert primary_doc_type(records) == "b"
