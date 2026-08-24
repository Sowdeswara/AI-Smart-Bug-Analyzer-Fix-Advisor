"""
main.py

FastAPI application entry point for the AI Smart Bug Analyzer & Fix Advisor
backend with Multi-Agent Analysis Framework and RAG Retrieval.

Run locally with:
    uvicorn main:app --reload --port 8000

Registers:
    - GET  /health
    - POST /submit-bug
    - POST /extract-document
"""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api import bug_submission, document_extraction, health, analytics, knowledge_base
from config import settings
from utils.logger import get_logger
from services.retrieval_service import initialize_embedder
from api.bug_submission import orchestrator

logger = get_logger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI Smart Bug Analyzer REST API: Multi-Agent Analysis Framework, "
        "document parsing, ChromaDB semantic search, triage, and log analysis."
    ),
)

# --- CORS: allow the React frontend (localhost:3000 by default) to call this API ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Register routers ---
app.include_router(health.router)
app.include_router(bug_submission.router)
app.include_router(document_extraction.router)
app.include_router(analytics.router)
app.include_router(knowledge_base.router)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """
    Return a consistent {"status": "error", "detail": ...} JSON shape for
    every HTTPException raised anywhere in the app, instead of FastAPI's
    default {"detail": ...} shape, so the frontend always knows what to expect.
    """
    logger.warning("HTTPException on %s %s: %s", request.method, request.url.path, exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "detail": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catch-all handler for any unexpected exception so the API never leaks
    a raw stack trace to the client and always returns structured JSON.
    """
    logger.error("Unhandled exception on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"status": "error", "detail": "An unexpected error occurred."},
    )


@app.on_event("startup")
async def on_startup() -> None:
    logger.info(
        "%s v%s starting up in '%s' environment. Upload dir: %s",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
        settings.UPLOAD_DIR,
    )
    initialize_embedder()
    orchestrator.initialize()
