"""
schemas.py

Pydantic v2 models describing the request and response shapes for every
API endpoint in this phase of the project:

- GET  /health
- POST /submit-bug
- POST /extract-document

These models are the single source of truth for the JSON contract between
the FastAPI backend and the React frontend.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    """Response returned by GET /health."""

    status: str = Field(..., examples=["ok"])
    app_name: str
    version: str
    environment: str


# ---------------------------------------------------------------------------
# Shared building blocks
# ---------------------------------------------------------------------------

class UploadedFileInfo(BaseModel):
    """Metadata describing a single uploaded file."""

    original_filename: str
    saved_filename: str
    file_type: str
    size_bytes: int
    extracted_text_preview: str = Field(
        default="",
        description="First N characters of extracted text for quick preview.",
    )


# ---------------------------------------------------------------------------
# POST /submit-bug
# ---------------------------------------------------------------------------

class Analysis(BaseModel):
    severity: str
    category: str
    root_cause: str
    confidence: int
    recommended_fix: List[str]


class MatchingFactors(BaseModel):
    exception_type: bool
    stack_trace_similarity: int
    keywords: int
    component: str


class HistoricalBug(BaseModel):
    project: str
    bug_id: str
    summary: str
    similarity: int
    severity: str
    status: str
    resolution: str
    component: str
    matching_factors: Optional[MatchingFactors] = None


class RetrievalMetadata(BaseModel):
    query_time_ms: int
    retrieved_count: int
    embedding_model: str


class AgentExecution(BaseModel):
    name: str
    status: str
    execution_time_ms: float = 0.0
    execution_time_display: Optional[str] = None
    inputs: str
    decision_process: str
    evidence_used: List[str]
    warnings: List[str]
    final_output: dict


class ExecutionTimeline(BaseModel):
    retrieval_ms: float = 0.0
    triage_ms: float = 0.0
    log_analysis_ms: float = 0.0
    storage_ms: float = 0.0
    total_ms: float = 0.0
    retrieval_display: Optional[str] = None
    triage_display: Optional[str] = None
    log_analysis_display: Optional[str] = None
    storage_display: Optional[str] = None
    total_display: Optional[str] = None


class BugSubmissionResponse(BaseModel):
    """
    Final structured JSON response returned by POST /submit-bug.

    Matches the exact contract required by the project specification.
    """

    status: str = Field(..., examples=["success"])
    submission_id: str
    bug_title: str
    bug_description: str
    stack_trace: Optional[str] = ""
    uploaded_files: List[UploadedFileInfo] = Field(default_factory=list)
    combined_text: str
    processed_text: str
    message: str
    
    # New AI Analysis and RAG fields
    analysis: Optional[Analysis] = None
    historical_bugs: List[HistoricalBug] = Field(default_factory=list)
    retrieval_metadata: Optional[RetrievalMetadata] = None
    agent_executions: List[AgentExecution] = Field(default_factory=list)
    execution_timeline: Optional[ExecutionTimeline] = None


# ---------------------------------------------------------------------------
# POST /extract-document
# ---------------------------------------------------------------------------

class DocumentExtractionResult(BaseModel):
    """Result of extracting text from a single uploaded document."""

    filename: str
    file_type: str
    status: str = Field(..., examples=["success", "failed"])
    extracted_text: str = ""
    error: Optional[str] = None


class DocumentExtractionResponse(BaseModel):
    """Response returned by POST /extract-document."""

    status: str = Field(..., examples=["success"])
    results: List[DocumentExtractionResult]


# ---------------------------------------------------------------------------
# Generic error response
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    """Standard structure used for error responses across the API."""

    status: str = "error"
    detail: str


# ---------------------------------------------------------------------------
# POST /knowledge-base/resolve
# ---------------------------------------------------------------------------

class KnowledgeBaseResolveRequest(BaseModel):
    """Request payload for confirming a bug resolution and triggering KB growth."""
    
    submission_id: str = Field(..., description="The unique ID of the analyzed bug submission.")
    resolved: bool = Field(..., description="Explicit human confirmation that the bug is resolved.")
    resolution_text: str = Field(..., description="The confirmed resolution or fix applied by the developer.")


class KnowledgeBaseResolveResponse(BaseModel):
    """Response returned when attempting to resolve a bug and grow the KB."""
    
    status: str = Field(..., description="'accepted' or 'rejected'")
    submission_id: str
    knowledge_base_status: str = Field(..., description="'queued', 'not_ingested', or 'failed'")
    reason: Optional[str] = Field(default=None, description="Explanation if rejected.")

