import logging

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from common import normalize_for_json, validate_upload
from config import SUPPORTED_EXTENSIONS, VOTER_OCR_LABELS
from pipeline import KycOcrPipeline


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ocr-intelligence")

app = FastAPI(
    title="OCR Intelligence API",
    description="Classifies KYC documents first, then routes supported document types to OCR.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    logger.info("Starting OCR Intelligence models")
    app.state.pipeline = KycOcrPipeline()
    app.state.pipeline.load()
    logger.info("OCR Intelligence startup complete")


@app.get("/")
def home():
    return {
        "status": "ok",
        "message": "OCR Intelligence API is running",
        "flow": "upload -> classify KYC document -> run OCR only for voter_id",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "supported_upload_types": sorted(SUPPORTED_EXTENSIONS),
        "supported_ocr_documents": sorted(VOTER_OCR_LABELS),
    }


@app.post("/kyc/ocr")
async def classify_then_ocr(file: UploadFile = File(...)):
    validate_upload(file)

    try:
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        result = await run_in_threadpool(
            app.state.pipeline.process,
            file_bytes,
            file.filename or "uploaded_file",
        )

        return JSONResponse(content=normalize_for_json(result))

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("KYC OCR flow failed for %s", file.filename)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
