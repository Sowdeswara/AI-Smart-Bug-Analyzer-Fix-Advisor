"""
document_extraction.py

Implements POST /extract-document - a standalone endpoint that accepts
one or more documents and returns the extracted plain text for each,
without requiring a full bug submission. Useful for previewing extracted
text on the frontend before final submission, and for testing the parser
layer independently.
"""

from typing import List

from fastapi import APIRouter, File, HTTPException, UploadFile

from document_processors.base_parser import DocumentParsingError
from document_processors.parser_factory import extract_text_from_file
from models.schemas import DocumentExtractionResponse, DocumentExtractionResult
from utils.file_utils import (
    build_safe_filename,
    save_file_to_disk,
    validate_file_count,
    validate_file_extension,
    validate_file_size,
)
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["Document Extraction"])


@router.post("/extract-document", response_model=DocumentExtractionResponse)
async def extract_document(files: List[UploadFile] = File(...)) -> DocumentExtractionResponse:
    """
    Extract plain text from one or more uploaded documents.

    Each file is processed independently: if one file fails to parse
    (unsupported format, corrupted content, etc.), the others still
    return their extracted text. The overall response status is
    "success" if at least one file was processed, and results contains
    the per-file outcome.
    """
    validate_file_count(files)
    results: List[DocumentExtractionResult] = []

    for upload in files:
        filename = upload.filename or "unknown_file"

        try:
            extension = validate_file_extension(filename)
            contents = await validate_file_size(upload)

            safe_filename = build_safe_filename(filename)
            saved_path = save_file_to_disk(safe_filename, contents)

            extracted_text = extract_text_from_file(saved_path)

            results.append(
                DocumentExtractionResult(
                    filename=filename,
                    file_type=extension,
                    status="success",
                    extracted_text=extracted_text,
                )
            )
            logger.info("Successfully extracted text from '%s'", filename)

        except DocumentParsingError as exc:
            logger.warning("Parsing failed for '%s': %s", filename, exc)
            results.append(
                DocumentExtractionResult(
                    filename=filename,
                    file_type="unknown",
                    status="failed",
                    extracted_text="",
                    error=str(exc),
                )
            )

        except HTTPException as exc:
            # Raised by validate_file_extension / validate_file_size for this
            # specific file (unsupported type, too large, etc.). Treated as a
            # per-file failure rather than aborting the whole batch.
            logger.warning("Validation failed for '%s': %s", filename, exc.detail)
            results.append(
                DocumentExtractionResult(
                    filename=filename,
                    file_type="unknown",
                    status="failed",
                    extracted_text="",
                    error=str(exc.detail),
                )
            )

        except Exception as exc:  # noqa: BLE001 - isolate failures per file
            logger.error("Unexpected error processing '%s': %s", filename, exc)
            results.append(
                DocumentExtractionResult(
                    filename=filename,
                    file_type="unknown",
                    status="failed",
                    extracted_text="",
                    error=f"Unexpected error: {exc}",
                )
            )

    return DocumentExtractionResponse(status="success", results=results)
