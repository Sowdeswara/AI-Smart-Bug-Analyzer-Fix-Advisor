import asyncio
from fastapi import APIRouter, BackgroundTasks, HTTPException
from typing import Dict, Any

from models.schemas import KnowledgeBaseResolveRequest, KnowledgeBaseResolveResponse
from services.knowledge_service import KnowledgeService
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/knowledge-base", tags=["Knowledge Base"])
knowledge_service = KnowledgeService()


def background_ingestion(submission_id: str, resolution_text: str, record: Any) -> None:
    """Wrapper for background execution."""
    success = knowledge_service.ingest_to_chromadb(submission_id, resolution_text, record)
    if success:
        logger.info(f"Background ingestion succeeded for {submission_id}")
    else:
        logger.error(f"Background ingestion failed for {submission_id}")


@router.post("/resolve", response_model=KnowledgeBaseResolveResponse)
async def resolve_bug(request: KnowledgeBaseResolveRequest, background_tasks: BackgroundTasks):
    """
    Endpoint for a human developer to explicitly confirm a bug resolution.
    If the quality gate passes, the bug is queued for background ingestion into ChromaDB.
    """
    logger.info("Received resolution for submission_id=%s", request.submission_id)
    
    passed, reason, record = knowledge_service.evaluate_quality_gate(
        submission_id=request.submission_id,
        resolved=request.resolved,
        resolution_text=request.resolution_text
    )
    
    if not passed:
        logger.warning("Submission %s rejected by Quality Gate: %s", request.submission_id, reason)
        return KnowledgeBaseResolveResponse(
            status="rejected",
            submission_id=request.submission_id,
            knowledge_base_status="not_ingested",
            reason=reason
        )
        
    # Queue for background processing
    logger.info("Quality Gate passed for submission %s. Queueing for ingestion.", request.submission_id)
    background_tasks.add_task(background_ingestion, request.submission_id, request.resolution_text, record)
    
    return KnowledgeBaseResolveResponse(
        status="accepted",
        submission_id=request.submission_id,
        knowledge_base_status="queued"
    )
