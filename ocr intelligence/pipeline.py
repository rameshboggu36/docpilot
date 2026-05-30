import base64
import logging

from config import VOTER_OCR_LABELS, required_paths
from doc_classification.classifier import DocumentClassifier
from common import ensure_paths_exist
from voter_id.ocr_engine import VoterIdOcrEngine


logger = logging.getLogger("ocr-intelligence.pipeline")


class KycOcrPipeline:
    def __init__(self):
        self.document_classifier = DocumentClassifier()
        self.voter_id_ocr = VoterIdOcrEngine()
        self.loaded = False

    def load(self):
        ensure_paths_exist(required_paths())
        self.document_classifier.load()
        self.voter_id_ocr.load()
        self.loaded = True

    def process(self, file_bytes: bytes, filename: str):
        if not self.loaded:
            raise RuntimeError("KYC OCR pipeline is not loaded")

        classification_result = self.document_classifier.classify(file_bytes, filename)
        document_type = classification_result.primary_doc_type
        ocr_supported = document_type in VOTER_OCR_LABELS

        response = {
            "status": "success",
            "filename": filename,
            "document_type": document_type,
            "classification": classification_result.records,
            "ocr_supported": ocr_supported,
            "ocr_output": None,
            "message": "OCR is currently implemented only for voter documents.",
        }

        if ocr_supported:
            base64_payload = base64.b64encode(file_bytes).decode("ascii")
            voter_result = self.voter_id_ocr.run(base64_payload, filename)
            response["ocr_output"] = voter_result.api_records
            response["dev_output"] = voter_result.dev_output
            response["message"] = "Voter document classified and OCR completed."
            logger.info("Voter OCR completed for %s", filename)
        else:
            logger.info("OCR skipped for %s classified as %s", filename, document_type)

        return response
