import os
import time
import logging
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    File,
    Form,
    UploadFile,
    HTTPException,
    status,
    Request,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Internal module imports
from schemas import AnalysisResponse
from pdf_parser import extract_text_from_pdf, extract_detailed_resume_data
from ai_engine import analyze_resume_with_job, get_ai_engine

# =====================================================================
# LOGGING CONFIGURATION
# =====================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("JobReadyAI.API")

# =====================================================================
# APP LIFESPAN & INITIALIZATION
# =====================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes and verifies the AI Engine on server startup."""
    logger.info("Starting JobReadyAI Backend Server...")
    try:
        engine = get_ai_engine()
        active_models = engine._discover_active_models()
        logger.info(f"AI Engine online! Active Groq models ready: {active_models}")
    except Exception as exc:
        logger.error(f"Startup Warning - Groq API initialization issue: {exc}")
    yield
    logger.info("Shutting down JobReadyAI Backend Server...")


app = FastAPI(
    title="JobReadyAI - Career Readiness & Skill Gap Engine",
    description="Enterprise-grade AI engine that extracts skills from resumes, audits job requirements, and generates personalized roadmaps.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# =====================================================================
# CORS MIDDLEWARE (Allows React Vite frontend to talk to FastAPI)
# =====================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",  # Fallback for local network / preview testing
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================================
# REQUEST TIMING & LATENCY MIDDLEWARE
# =====================================================================
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time-Seconds"] = f"{process_time:.3f}"
    return response


# =====================================================================
# REQUEST SCHEMAS FOR JSON-ONLY REQUESTS
# =====================================================================
class AnalyzeTextRequest(BaseModel):
    resume_text: str = Field(..., min_length=20, description="Raw plain text of the resume")
    job_description: str = Field(..., min_length=15, description="Full text of the target job description")


# =====================================================================
# API ROUTES
# =====================================================================

@app.get("/", tags=["Health"])
def root_status() -> Dict[str, Any]:
    """Root welcoming endpoint with system status."""
    return {
        "status": "online",
        "service": "JobReadyAI Backend Engine",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
def health_check() -> Dict[str, Any]:
    """Health probe for monitoring and container orchestration."""
    try:
        engine = get_ai_engine()
        active_models = engine._discover_active_models()
        return {
            "status": "healthy",
            "groq_connection": "connected",
            "available_models": active_models,
            "timestamp": time.time(),
        }
    except Exception as exc:
        return {
            "status": "degraded",
            "groq_connection": f"error: {str(exc)}",
            "timestamp": time.time(),
        }


@app.post(
    "/api/analyze",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    tags=["Analysis"],
    summary="Primary Analysis Route: Upload PDF Resume + Job Description",
)
async def analyze_resume_endpoint(
    resume_file: Optional[UploadFile] = File(None, description="Candidate Resume PDF"),
    resume_text_fallback: Optional[str] = Form(None, description="Optional raw resume text if no PDF"),
    job_description: str = Form(..., description="Target Job Description text"),
):
    """
    Main endpoint used by the React web application:
    1. Validates and parses the uploaded Resume PDF using spatial layout analysis.
    2. Runs deterministic Python skill auditing and entity extraction.
    3. Calls Groq LLM with multi-model fallback.
    4. Returns a 100% validated Readiness Score, Matched/Missing Skills, Roadmap, and Projects.
    """
    # 1. Validate Job Description
    clean_jd = (job_description or "").strip()
    if len(clean_jd) < 15:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job description is too short. Please paste at least 15 characters of the job posting.",
        )

    # 2. Extract Resume Text from either uploaded PDF or fallback text
    resume_text = ""

    if resume_file is not None and resume_file.filename:
        # Check file extension
        filename_lower = resume_file.filename.lower()
        if not filename_lower.endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{resume_file.filename}'. Please upload a .pdf document.",
            )

        # Read file bytes into memory
        try:
            file_bytes = await resume_file.read()
        except Exception as exc:
            logger.error(f"Failed to read uploaded file: {exc}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to read the uploaded file from the request.",
            )

        if len(file_bytes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded PDF file is empty (0 bytes).",
            )

        if len(file_bytes) > 25 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="The uploaded PDF exceeds the 25MB maximum size limit.",
            )

        # Parse text using our enterprise layout-aware PDF parser
        try:
            resume_text = extract_text_from_pdf(file_bytes)
            logger.info(
                f"Successfully parsed PDF '{resume_file.filename}' ({len(resume_text.split())} words extracted)"
            )
        except ValueError as val_err:
            logger.warning(f"PDF parsing error: {val_err}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(val_err),
            )
        except Exception as exc:
            logger.error(f"Unexpected PDF parser error: {exc}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error processing PDF document: {str(exc)}",
            )

    elif resume_text_fallback and resume_text_fallback.strip():
        resume_text = resume_text_fallback.strip()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a resume by either uploading a PDF file or pasting plain text.",
        )

    # 3. Verify extracted resume text has sufficient content
    if len(resume_text.strip()) < 25:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The resume text could not be extracted or contains insufficient text. Please verify your PDF is not a flat image.",
        )

    # 4. Execute AI Analysis Pipeline
    try:
        analysis_result = analyze_resume_with_job(
            resume_text=resume_text,
            job_description=clean_jd,
        )
        return analysis_result

    except ValueError as val_err:
        logger.error(f"Validation error during AI analysis: {val_err}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(val_err),
        )
    except RuntimeError as r_err:
        logger.error(f"AI API error: {r_err}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Engine failure: {str(r_err)}",
        )
    except Exception as exc:
        logger.error(f"Unexpected analysis failure: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected internal error occurred during analysis: {str(exc)}",
        )


@app.post(
    "/api/analyze-json",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    tags=["Analysis"],
    summary="Alternative Analysis Route: Direct JSON Payload",
)
def analyze_text_endpoint(payload: AnalyzeTextRequest):
    """Direct JSON endpoint for headless API clients."""
    try:
        return analyze_resume_with_job(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
        )
    except Exception as exc:
        logger.error(f"JSON analysis error: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@app.post(
    "/api/parse-resume-pdf",
    tags=["Utilities"],
    summary="Utility Route: Inspect extracted text and metadata from a PDF without running full AI analysis",
)
async def preview_pdf_extraction(resume_file: UploadFile = File(...)):
    """Allows testing PDF parsing in isolation, returning words, pages, and detected links."""
    if not resume_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are supported.")

    file_bytes = await resume_file.read()
    try:
        return extract_detailed_resume_data(file_bytes)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))


# =====================================================================
# GLOBAL EXCEPTION HANDLER
# =====================================================================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected server error occurred.",
            "detail": str(exc),
        },
    )


# =====================================================================
# LOCAL DEVELOPMENT ENTRY POINT
# =====================================================================
if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    logger.info(f"Launching Uvicorn server on http://127.0.0.1:{port} ...")
    uvicorn.run("main:app", host="127.0.0.1", port=port, reload=True)