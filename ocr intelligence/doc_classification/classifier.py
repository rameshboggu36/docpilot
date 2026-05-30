import logging
import threading
from dataclasses import dataclass

from config import (
    CUSTOMER_FACE_LABELS,
    CUSTOMER_FACE_MODEL_PATH,
    DOC_CLASSIFICATION_YOLO_PATH,
)
from common import dataframe_to_records, image_for_classification, primary_doc_type


logger = logging.getLogger("ocr-intelligence.doc-classification")


@dataclass
class ClassificationResult:
    records: list[dict]
    primary_doc_type: str


class DocumentClassifier:
    def __init__(self):
        self.module = None
        self.doc_model = None
        self.customer_face_model = None
        self._lock = threading.Lock()

    def load(self):
        import tensorflow as tf
        import torch
        from .doc_classifier_core import inference_image

        logger.info("Using local document classification implementation from ocr intelligence/doc_classification")
        self.module = inference_image

        logger.info("Loading document classification YOLO model from %s", DOC_CLASSIFICATION_YOLO_PATH)
        self.doc_model = torch.hub.load(
            "ultralytics/yolov5",
            "custom",
            path=str(DOC_CLASSIFICATION_YOLO_PATH),
            force_reload=False,
        )

        logger.info("Loading customer-face model from %s", CUSTOMER_FACE_MODEL_PATH)
        self.customer_face_model = tf.keras.models.load_model(
            str(CUSTOMER_FACE_MODEL_PATH),
            compile=False,
        )

    def classify(self, file_bytes: bytes, filename: str) -> ClassificationResult:
        if self.module is None or self.doc_model is None or self.customer_face_model is None:
            raise RuntimeError("DocumentClassifier is not loaded")

        image = image_for_classification(file_bytes, filename)

        with self._lock:
            class_df, _, _ = self.module(
                image,
                self.doc_model,
                CUSTOMER_FACE_LABELS,
                self.customer_face_model,
            )

        records = dataframe_to_records(class_df)
        return ClassificationResult(
            records=records,
            primary_doc_type=primary_doc_type(records),
        )
