import json
import logging
import threading
from dataclasses import dataclass

from config import PINCODE_JSON_PATH, VOTER_ID_YOLO_PATH
from common import dataframe_to_records, normalize_for_json


logger = logging.getLogger("ocr-intelligence.voter-id")


@dataclass
class VoterOcrResult:
    api_records: list[dict]
    dev_output: dict


class VoterIdOcrEngine:
    def __init__(self):
        self.voter_ocr_function = None
        self.pincode_dict = None
        self.voter_yolo = None
        self.ocr_model = None
        self._lock = threading.Lock()

    def load(self):
        import torch
        from paddleocr import PaddleOCR
        from .main_voter_ocr import voter_ocr_function

        logger.info("Using local VoterID OCR implementation from ocr intelligence/voter_id")
        self.voter_ocr_function = voter_ocr_function

        logger.info("Loading pincode dictionary from %s", PINCODE_JSON_PATH)
        with PINCODE_JSON_PATH.open() as pincode_file:
            self.pincode_dict = json.load(pincode_file)

        logger.info("Loading VoterID YOLO model from %s", VOTER_ID_YOLO_PATH)
        self.voter_yolo = torch.hub.load(
            "ultralytics/yolov5",
            "custom",
            path=str(VOTER_ID_YOLO_PATH),
            force_reload=False,
        )

        logger.info("Loading PaddleOCR for VoterID")
        self.ocr_model = PaddleOCR(
            ocr_version="PP-OCRv4",
            use_angle_cls=True,
            lang="en",
        )

    def run(self, image_base64: str, filename: str) -> VoterOcrResult:
        if any(
            model is None
            for model in [
                self.voter_ocr_function,
                self.pincode_dict,
                self.voter_yolo,
                self.ocr_model,
            ]
        ):
            raise RuntimeError("VoterIdOcrEngine is not loaded")

        with self._lock:
            final_df, dev_output = self.voter_ocr_function(
                ref_id="NA",
                doc_name=filename,
                img_base64_str=image_base64,
                pincode_dict=self.pincode_dict,
                vid_yolo=self.voter_yolo,
                ocr=self.ocr_model,
            )

        return VoterOcrResult(
            api_records=dataframe_to_records(final_df),
            dev_output=normalize_for_json(dev_output),
        )
