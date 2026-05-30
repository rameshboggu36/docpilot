from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR.parent

DOC_CLASSIFICATION_SOURCE_DIR = WORKSPACE_DIR / "Document Classification" / "inference" / "src"
DOC_CLASSIFICATION_YOLO_PATH = DOC_CLASSIFICATION_SOURCE_DIR / "yolo_05062023.pt"
CUSTOMER_FACE_MODEL_PATH = DOC_CLASSIFICATION_SOURCE_DIR / "withoutNormalization_customer_photo_model_accuracy.h5"

VOTER_ID_SOURCE_DIR = WORKSPACE_DIR / "VoterID OCR" / "Inference" / "src"
VOTER_ID_YOLO_PATH = VOTER_ID_SOURCE_DIR / "voterid_yolo_2024Jan04.pt"
PINCODE_JSON_PATH = VOTER_ID_SOURCE_DIR / "pincode_details_2024MAR18.json"

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf"}
CUSTOMER_FACE_LABELS = ["customer_face", "misc"]
VOTER_OCR_LABELS = {"voter_id", "cutoff_voter"}


def required_paths():
    return [
        DOC_CLASSIFICATION_YOLO_PATH,
        CUSTOMER_FACE_MODEL_PATH,
        VOTER_ID_YOLO_PATH,
        PINCODE_JSON_PATH,
    ]
