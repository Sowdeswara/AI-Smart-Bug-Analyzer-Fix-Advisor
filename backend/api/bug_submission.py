"""
bug_submission.py

Implements POST /submit-bug - the core endpoint of this phase.

Flow:
    1. Validate required fields (title, description) and optional files.
    2. Save and extract text from each uploaded document.
    3. Merge bug description + stack trace + extracted document text
       into combined_text.
    4. Run the full cleaning pipeline to produce processed_text.
    5. Return the structured JSON response required by the project spec.

No AI analysis, agents, or vector storage happens here - this endpoint
only prepares clean, structured data for future milestones.
"""

import time
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from document_processors.base_parser import DocumentParsingError
from document_processors.parser_factory import extract_text_from_file
from models.schemas import BugSubmissionResponse, UploadedFileInfo, AgentExecution, ExecutionTimeline
from preprocessing.text_cleaner import (
    build_combined_text,
    build_processed_text,
    clean_stack_trace,
    clean_text,
)
from utils.file_utils import (
    build_safe_filename,
    save_file_to_disk,
    validate_file_count,
    validate_file_extension,
    validate_file_size,
)
from orchestrator.agent_orchestrator import AgentOrchestrator
from models.agent_outputs import SubmissionData
from services.storage_service import save_analysis_result
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["Bug Submission"])

# Length of the preview stored per uploaded file in the response.
_PREVIEW_LENGTH = 300

# Global orchestrator instance for this route
orchestrator = AgentOrchestrator()


@router.post("/submit-bug", response_model=BugSubmissionResponse)
async def submit_bug(
    title: str = Form(...),
    description: str = Form(...),
    stack_trace: Optional[str] = Form(default=""),
    files: Optional[List[UploadFile]] = File(default=None),
) -> BugSubmissionResponse:
    """
    Accept a bug submission (title, description, optional stack trace,
    optional supporting documents) and return structured, preprocessed
    data ready for future AI agent consumption.
    """
    # --- Validate required fields ---
    if not title or not title.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bug title is required.",
        )
    if not description or not description.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bug description is required.",
        )

    uploaded_files = files or []
    validate_file_count(uploaded_files)

    logger.info(
        "Received bug submission '%s' with %d file(s)", title, len(uploaded_files)
    )

    # --- Process each uploaded file ---
    uploaded_file_infos: List[UploadedFileInfo] = []
    document_texts: List[str] = []

    for upload in uploaded_files:
        filename = upload.filename or "unknown_file"

        # Extension and size validation raise HTTPException directly - a bad
        # file in a bug submission is treated as a hard request error, since
        # the user should fix and resubmit rather than silently lose a file.
        extension = validate_file_extension(filename)
        contents = await validate_file_size(upload)

        safe_filename = build_safe_filename(filename)
        saved_path = save_file_to_disk(safe_filename, contents)

        try:
            extracted_text = extract_text_from_file(saved_path)
        except DocumentParsingError as exc:
            logger.error("Failed to extract text from '%s': %s", filename, exc)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Could not process file '{filename}': {exc}",
            ) from exc

        document_texts.append(extracted_text)
        uploaded_file_infos.append(
            UploadedFileInfo(
                original_filename=filename,
                saved_filename=safe_filename,
                file_type=extension,
                size_bytes=len(contents),
                extracted_text_preview=extracted_text[:_PREVIEW_LENGTH],
            )
        )

    # --- Preprocess and combine text ---
    cleaned_description = clean_text(description)
    cleaned_form_stack_trace = clean_stack_trace(stack_trace)
    cleaned_doc_texts = [clean_stack_trace(dt) for dt in document_texts if dt and dt.strip()]

    # Combine stack trace from form and uploaded documents (e.g. PDF/log/txt files)
    if cleaned_form_stack_trace and cleaned_doc_texts:
        effective_stack_trace = f"{cleaned_form_stack_trace}\n\n" + "\n\n".join(cleaned_doc_texts)
    elif cleaned_doc_texts:
        effective_stack_trace = "\n\n".join(cleaned_doc_texts)
    else:
        effective_stack_trace = cleaned_form_stack_trace

    combined_text = build_combined_text(
        bug_description=description,
        stack_trace=effective_stack_trace,
        document_texts=document_texts,
    )
    processed_text = build_processed_text(combined_text)

    logger.info(
        "Processed bug submission '%s': combined_text=%d chars, processed_text=%d chars, effective_stack_trace=%d chars",
        title,
        len(combined_text),
        len(processed_text),
        len(effective_stack_trace),
    )
    
    # --- RAG and Agent Analysis ---
    submission_data = SubmissionData(
        title=title.strip(),
        description=cleaned_description,
        stack_trace=effective_stack_trace,
        uploaded_files=[u.model_dump() for u in uploaded_file_infos],
        combined_text=combined_text,
        processed_text=processed_text,
    )

    t1 = time.perf_counter()
    context = orchestrator.analyze(submission_data)
    t2 = time.perf_counter()
    logger.info("Agent orchestrator took %.3f seconds.", t2 - t1)

    # Map back to old Analysis schema to preserve frontend compatibility
    analysis_dict = {
        "severity": context.triage.severity if context.triage else "Medium",
        "category": context.triage.affected_component if context.triage else "Unknown",
        "root_cause": (
            f"Exception: {context.log_analysis.exception_type} at {context.log_analysis.failure_point}"
            if context.log_analysis and not context.log_analysis.exception_type.startswith("Not Available")
            else (context.triage.reasoning if context.triage else "Insufficient data to determine root cause.")
        ),
        "confidence": int((context.triage.confidence * 100)) if context.triage else 0,
        "recommended_fix": [
            "Investigate the system logs.",
            "Reproduce the issue locally."
        ]
    }

    # Helper for timing formatting
    def format_ms(val: float) -> str:
        if val <= 0:
            return "< 0.1 ms"
        elif val < 0.01:
            return "< 0.01 ms"
        elif val < 1.0:
            return f"{val:.2f} ms"
        elif val < 1000:
            return f"{val:.1f} ms"
        else:
            return f"{val / 1000.0:.2f} s"

    # Extract agent executions for explainability
    agent_executions = []
    triage_ms = 0.0
    triage_disp = "< 1 ms"
    log_analysis_ms = 0.0
    log_analysis_disp = "< 1 ms"

    if context.triage:
        triage_timing = next((a for a in context.agent_timings if a.agent_name == "triage"), None)
        triage_ms = triage_timing.execution_time_ms if triage_timing else 0.0
        triage_disp = triage_timing.execution_time_display if (triage_timing and triage_timing.execution_time_display) else format_ms(triage_ms)
        agent_executions.append(AgentExecution(
            name="Triage Agent",
            status=context.triage.status,
            execution_time_ms=triage_ms,
            execution_time_display=triage_disp,
            inputs="Title, Description, Stack Trace, Historical Bugs",
            decision_process=context.triage.decision_process,
            evidence_used=context.triage.evidence_used,
            warnings=context.triage.warnings,
            final_output=context.triage.model_dump()
        ))

    if context.log_analysis:
        log_timing = next((a for a in context.agent_timings if a.agent_name == "log_analysis"), None)
        log_analysis_ms = log_timing.execution_time_ms if log_timing else 0.0
        log_analysis_disp = log_timing.execution_time_display if (log_timing and log_timing.execution_time_display) else format_ms(log_analysis_ms)
        agent_executions.append(AgentExecution(
            name="Log Analysis Agent",
            status=context.log_analysis.status,
            execution_time_ms=log_analysis_ms,
            execution_time_display=log_analysis_disp,
            inputs="Stack Trace",
            decision_process=context.log_analysis.decision_process,
            evidence_used=context.log_analysis.evidence_used,
            warnings=context.log_analysis.warnings,
            final_output=context.log_analysis.model_dump()
        ))

    t3 = time.perf_counter()
    save_analysis_result(context)
    t4 = time.perf_counter()
    storage_ms = round((t4 - t3) * 1000, 2)
    storage_disp = format_ms(storage_ms)

    ret_meta = (
        context.retrieval_metadata
        if isinstance(context.retrieval_metadata, dict)
        else (
            context.retrieval_metadata.model_dump()
            if hasattr(context.retrieval_metadata, "model_dump")
            else {}
        )
    )
    ret_timing = next((a for a in context.agent_timings if a.agent_name == "retrieval"), None)
    retrieval_ms = ret_timing.execution_time_ms if ret_timing else float(ret_meta.get("query_time_ms", 0.0))
    retrieval_disp = ret_timing.execution_time_display if (ret_timing and ret_timing.execution_time_display) else format_ms(retrieval_ms)
    total_ms = round((t4 - t1) * 1000, 2)
    total_disp = format_ms(total_ms)

    execution_timeline = ExecutionTimeline(
        retrieval_ms=retrieval_ms,
        triage_ms=triage_ms,
        log_analysis_ms=log_analysis_ms,
        storage_ms=storage_ms,
        total_ms=total_ms,
        retrieval_display=retrieval_disp,
        triage_display=triage_disp,
        log_analysis_display=log_analysis_disp,
        storage_display=storage_disp,
        total_display=total_disp,
    )

    return BugSubmissionResponse(
        status="success",
        submission_id=submission_data.submission_id,
        bug_title=title.strip(),
        bug_description=cleaned_description,
        stack_trace=effective_stack_trace,
        uploaded_files=uploaded_file_infos,
        combined_text=combined_text,
        processed_text=processed_text,
        message="Bug submission processed successfully.",
        analysis=analysis_dict,
        historical_bugs=context.historical_bugs,
        retrieval_metadata=context.retrieval_metadata,
        agent_executions=agent_executions,
        execution_timeline=execution_timeline
    )
