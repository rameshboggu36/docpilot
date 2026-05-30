# OCR Intelligence

FastAPI orchestration service for KYC document OCR.

This folder owns the API/orchestration code. It does not move or duplicate model files; it references the existing model paths in:

- `../Document Classification/inference/src`
- `../VoterID OCR/Inference/src`

## Flow

1. Upload any supported KYC document.
2. `doc_classification/` runs the existing Document Classification model.
3. If the classified document type is `voter_id` or `cutoff_voter`, `voter_id/` runs the existing VoterID OCR pipeline.
4. For Aadhaar, PAN, driving licence, passport, face, or miscellaneous documents, return classification output only.

Current OCR support: Voter ID only.

## Structure

```text
ocr intelligence/
  app.py                         # FastAPI endpoints only
  config.py                      # model/source paths and constants
  pipeline.py                    # classify -> route -> OCR orchestration
  common.py                      # upload/image/json helpers
  doc_classification/
    classifier.py                # robust wrapper around existing doc classifier
    doc_classifier_core.py       # local document-classification implementation
  voter_id/
    ocr_engine.py                # engine/model loader for VoterID OCR
    main_voter_ocr.py            # local VoterID OCR implementation
    voterid_regions.py           # local YOLO region postprocessing
    ocr_img_preprocess.py        # local OCR crop/rotation preprocessing
    ocr_inference.py             # local PaddleOCR assignment/postprocessing
    postprocess_*.py             # local field parsers
```

## Run

Use the existing `img_mdls` conda environment:

```bash
conda activate img_mdls
cd "/Users/bogguramesh/Downloads/own_setup/ocr intelligence"
uvicorn app:app --host 0.0.0.0 --port 9100 --reload
```

## Test

```bash
curl -X POST "http://localhost:9100/kyc/ocr" \
  -F "file=@../VoterID OCR/markdown_images/3009CD0294912_VID001_VOTER-ID1.jpg"
```

## Endpoints

- `GET /` - service info.
- `GET /health` - health check.
- `POST /kyc/ocr` - classify the uploaded KYC document and route to OCR if supported.

## Reused Existing Assets

- Document classifier:
  - `../Document Classification/inference/src/yolo_05062023.pt`
  - `../Document Classification/inference/src/withoutNormalization_customer_photo_model_accuracy.h5`
- Voter OCR:
  - `../VoterID OCR/Inference/src/voterid_yolo_2024Jan04.pt`
  - `../VoterID OCR/Inference/src/pincode_details_2024MAR18.json`

Supported upload types: `.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`, `.pdf`.
