import importlib.util
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import HTTPException, UploadFile
from pdf2image import convert_from_bytes
from PIL import Image, ImageSequence

from config import SUPPORTED_EXTENSIONS


def ensure_paths_exist(paths):
    missing_paths = [path for path in paths if not path.exists()]
    if missing_paths:
        joined_paths = ", ".join(str(path) for path in missing_paths)
        raise RuntimeError(f"Required model/source path(s) missing: {joined_paths}")


def load_module_from_path(module_name: str, module_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {module_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_upload(file: UploadFile):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {allowed}")


def image_for_classification(file_bytes: bytes, filename: str) -> Image.Image:
    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        pages = convert_from_bytes(file_bytes, first_page=1, last_page=1)
        if not pages:
            raise ValueError("PDF did not produce any image pages")
        return pages[0].convert("RGB")

    image = Image.open(BytesIO(file_bytes))
    if suffix in {".tif", ".tiff"}:
        image = next(ImageSequence.Iterator(image))

    return image.convert("RGB")


def normalize_for_json(value: Any):
    if isinstance(value, dict):
        return {key: normalize_for_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize_for_json(item) for item in value]
    if isinstance(value, tuple):
        return [normalize_for_json(item) for item in value]
    if isinstance(value, np.ndarray):
        return normalize_for_json(value.tolist())
    if isinstance(value, np.generic):
        return value.item()
    return value


def dataframe_to_records(df):
    return normalize_for_json(df.to_dict(orient="records"))


def primary_doc_type(classification_records: list[dict]):
    if not classification_records:
        return "misc"

    sorted_records = sorted(
        classification_records,
        key=lambda item: float(item.get("confidence", 0.0) or 0.0),
        reverse=True,
    )
    return sorted_records[0].get("doc_final_type", "misc")
