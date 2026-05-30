import logging
from typing import Iterable

import numpy as np
import pandas as pd
from PIL import Image


logger = logging.getLogger("ocr-intelligence.doc-classification.core")

DOC_LABELS = {
    "aadhaar_front": ("aadhar_card", 0),
    "aadhaar_rear": ("aadhar_card", 0),
    "aadhaar_doc": ("aadhar_card", 0),
    "pan_front": ("pan_card", 1),
    "pan_rear": ("pan_card", 1),
    "pan_doc": ("pan_card", 1),
    "driver_front": ("driver_doc", 2),
    "driver_rear": ("driver_doc", 2),
    "driver_doc": ("driver_doc", 2),
    "voter_front": ("voter_id", 3),
    "voter_rear": ("voter_id", 3),
    "passport_front": ("passport", 4),
    "passport_rear": ("passport", 4),
}

CUTOFF_LABELS = {
    "aadhar_card": ("cutoff_aadhar", 7),
    "pan_card": ("cutoff_pan", 8),
    "driver_doc": ("cutoff_driver", 9),
    "voter_id": ("cutoff_voter", 10),
    "passport": ("cutoff_passport", 11),
}

OUTPUT_COLUMNS = [
    "xmin",
    "ymin",
    "xmax",
    "ymax",
    "confidence",
    "class",
    "name",
    "doc_final_type",
    "doc_final_class",
]

MAIN_DOC_TYPES = {"aadhar_card", "pan_card", "driver_doc", "voter_id", "passport"}
FACE_CLASS_ID = 6
FACE_RAW_CLASS_ID = 12
MISC_CLASS_ID = 5
HIGH_CONFIDENCE_THRESHOLD = 0.88
LOW_CONFIDENCE_THRESHOLD = 0.75
CONFIDENCE_TIE_DELTA = 0.10


def empty_result(doc_type: str = "misc", class_id: int = MISC_CLASS_ID, confidence: float = 0.0):
    return pd.DataFrame(
        [
            {
                "xmin": 0.0,
                "ymin": 0.0,
                "xmax": 0.0,
                "ymax": 0.0,
                "confidence": float(confidence),
                "class": int(class_id),
                "name": doc_type if doc_type != "misc" else "NA",
                "doc_final_type": doc_type,
                "doc_final_class": int(class_id),
            }
        ],
        columns=OUTPUT_COLUMNS,
    )


def standardize_label(raw_label: str):
    return DOC_LABELS.get(str(raw_label), ("misc", MISC_CLASS_ID))


def normalize_sigmoid_confidence(value: float):
    value = float(value)
    return max(0.0, min(1.0, abs(value - 0.5) / 0.5))


def preprocess_face_image(image: Image.Image):
    resized = image.convert("RGB").resize((200, 200))
    return np.expand_dims(np.asarray(resized, dtype=np.float32), axis=0)


def run_face_classification(image: Image.Image, customer_cnn, labels: Iterable[str]):
    label_list = list(labels)
    if len(label_list) != 2:
        raise ValueError("Face classification labels must contain exactly two labels")

    prediction = customer_cnn.predict(preprocess_face_image(image), verbose=0)
    score = float(np.asarray(prediction).reshape(-1)[0])

    if score > 0.5:
        return label_list[1], normalize_sigmoid_confidence(score)

    return label_list[0], normalize_sigmoid_confidence(1.0 - score)


def apply_family_confidence_smoothing(df: pd.DataFrame):
    if df.empty:
        return df

    df = df.copy()
    for doc_type in MAIN_DOC_TYPES:
        mask = df["doc_final_type"] == doc_type
        if not mask.any():
            continue

        max_conf = float(df.loc[mask, "confidence"].max())
        min_conf = float(df.loc[mask, "confidence"].min())
        if max_conf - min_conf <= CONFIDENCE_TIE_DELTA:
            df.loc[mask, "confidence"] = max_conf

    return df


def apply_low_confidence_cutoffs(df: pd.DataFrame):
    df = df.copy()
    for idx, row in df.iterrows():
        doc_type = row["doc_final_type"]
        confidence = float(row["confidence"])
        if doc_type in CUTOFF_LABELS and confidence < LOW_CONFIDENCE_THRESHOLD:
            cutoff_label, cutoff_id = CUTOFF_LABELS[doc_type]
            df.at[idx, "doc_final_type"] = cutoff_label
            df.at[idx, "doc_final_class"] = cutoff_id

    return df


def standardize_detections(results_df: pd.DataFrame):
    if results_df is None or results_df.empty:
        return empty_result()

    df = results_df.copy()
    for column in OUTPUT_COLUMNS[:7]:
        if column not in df.columns:
            df[column] = 0 if column == "class" else "NA"

    df[["doc_final_type", "doc_final_class"]] = df.apply(
        lambda row: standardize_label(row["name"]),
        axis=1,
        result_type="expand",
    )
    df = apply_family_confidence_smoothing(df)
    return df[OUTPUT_COLUMNS].reset_index(drop=True)


def should_run_face_classifier(df: pd.DataFrame):
    main_doc_mask = df["doc_final_type"].isin(MAIN_DOC_TYPES)
    high_conf_mask = df["confidence"].astype(float) >= HIGH_CONFIDENCE_THRESHOLD
    return df.loc[main_doc_mask & high_conf_mask].empty


def replace_with_face_result(df: pd.DataFrame, pred_class: str, confidence: float):
    if pred_class != "customer_face":
        return df

    result = df.iloc[0:1, :].copy() if not df.empty else empty_result()
    result.loc[:, "doc_final_type"] = "customer_face"
    result.loc[:, "doc_final_class"] = FACE_CLASS_ID
    result.loc[:, "confidence"] = float(confidence)
    result.loc[:, "name"] = "customer_face"
    result.loc[:, "class"] = FACE_RAW_CLASS_ID
    return result[OUTPUT_COLUMNS].reset_index(drop=True)


def inference_image(image: Image.Image, doc_model: object, label: list, customer_cnn):
    results = doc_model(image)
    results_df = results.pandas().xyxy[0]

    df = standardize_detections(results_df)

    if should_run_face_classifier(df):
        pred_class, pred_conf = run_face_classification(image, customer_cnn, label)
        df = replace_with_face_result(df, pred_class, pred_conf)

    df = apply_low_confidence_cutoffs(df)
    df = df[OUTPUT_COLUMNS].reset_index(drop=True)

    logger.debug("Document classification result: %s", df.to_dict(orient="records"))
    return df, df["doc_final_type"], df["doc_final_class"]
