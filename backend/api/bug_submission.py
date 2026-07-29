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
from models.schemas import BugSubmissionResponse, UploadedFileInfo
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
from services.retrieval_service import retrieve_similar_bugs
from services.matching_service import calculate_matching_factors
from services.rule_analysis_service import generate_rule_based_analysis
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["Bug Submission"])

# Length of the preview stored per uploaded file in the response.
_PREVIEW_LENGTH = 300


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
    cleaned_stack_trace = clean_stack_trace(stack_trace)

    combined_text = build_combined_text(
        bug_description=description,
        stack_trace=stack_trace,
        document_texts=document_texts,
    )
    processed_text = build_processed_text(combined_text)

    logger.info(
        "Processed bug submission '%s': combined_text=%d chars, processed_text=%d chars",
        title,
        len(combined_text),
        len(processed_text),
    )
    
    # --- RAG and Mock Analysis ---
    retrieved_bugs, retrieval_meta = retrieve_similar_bugs(processed_text)
    
    t1 = time.perf_counter()
    historical_bugs = []
    for b in retrieved_bugs:
        factors = calculate_matching_factors(combined_text, b)
        b["matching_factors"] = factors
        historical_bugs.append(b)
    t2 = time.perf_counter()
    logger.info("Matching service took %.3f seconds.", t2 - t1)
        
    analysis = generate_rule_based_analysis(combined_text, historical_bugs)
    t3 = time.perf_counter()
    logger.info("Rule analysis took %.3f seconds.", t3 - t2)

    return BugSubmissionResponse(
        status="success",
        bug_title=title.strip(),
        bug_description=cleaned_description,
        stack_trace=cleaned_stack_trace,
        uploaded_files=uploaded_file_infos,
        combined_text=combined_text,
        processed_text=processed_text,
        message="Bug submission processed successfully.",
        analysis=analysis,
        historical_bugs=historical_bugs,
        retrieval_metadata=retrieval_meta
    )
