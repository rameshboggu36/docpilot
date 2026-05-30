import sys
from pathlib import Path

# Ensure the 'ocr intelligence' package directory is importable
ROOT = Path(__file__).resolve().parents[1] / "ocr intelligence"
sys.path.insert(0, str(ROOT))

from doc_classification import doc_classifier_core as dcc
import pandas as pd


def test_standardize_label_known():
    val = dcc.standardize_label("voter_front")
    assert isinstance(val, tuple)
    assert val[0] == "voter_id"


def test_normalize_sigmoid_confidence():
    out = dcc.normalize_sigmoid_confidence(0.6)
    assert abs(out - 0.2) < 1e-6


def test_empty_result_columns():
    df = dcc.empty_result()
    expected = [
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
    assert list(df.columns) == expected
    assert isinstance(df, pd.DataFrame)
