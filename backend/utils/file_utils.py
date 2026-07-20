"""
file_utils.py

Reusable utilities for validating and safely persisting uploaded files.

These helpers are shared by the bug submission and document extraction
API routes so file-handling logic (extension checks, size checks, safe
filenames) lives in exactly one place.
"""

import uuid
from pathlib import Path
from typing import List

from fastapi import HTTPException, UploadFile, status

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


def validate_file_extension(filename: str) -> str:
    """
    Validate that a filename has an allowed extension.

    Args:
        filename: Original filename as received from the client.

    Returns:
        The lowercased file extension (including the leading dot), e.g. ".pdf".

    Raises:
        HTTPException: 400 if the extension is missing or not supported.
    """
    extension = Path(filename).suffix.lower()

    if not extension:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{filename}' has no file extension.",
        )

    if extension not in settings.ALLOWED_FILE_EXTENSIONS:
        allowed = ", ".join(settings.ALLOWED_FILE_EXTENSIONS)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file type '{extension}' for file '{filename}'. "
                f"Allowed types: {allowed}"
            ),
        )

    return extension


def validate_file_count(files: List[UploadFile]) -> None:
    """
    Validate that the number of uploaded files does not exceed the configured limit.

    Raises:
        HTTPException: 400 if too many files were uploaded.
    """
    if len(files) > settings.MAX_FILES_PER_SUBMISSION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Too many files uploaded ({len(files)}). "
                f"Maximum allowed is {settings.MAX_FILES_PER_SUBMISSION}."
            ),
        )


async def validate_file_size(file: UploadFile) -> bytes:
    """
    Read a file's contents and validate it does not exceed the configured
    maximum size. Reading is required to check size since UploadFile does
    not reliably expose size before reading in all client scenarios.

    Args:
        file: The incoming UploadFile.

    Returns:
        The raw file contents as bytes.

    Raises:
        HTTPException: 400 if the file exceeds the maximum allowed size.
    """
    contents = await file.read()
    size_bytes = len(contents)

    if size_bytes > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"File '{file.filename}' exceeds the maximum allowed size "
                f"of {settings.MAX_FILE_SIZE_MB}MB."
            ),
        )

    # Reset pointer in case the caller needs to read the file again.
    await file.seek(0)
    return contents


def build_safe_filename(original_filename: str) -> str:
    """
    Build a collision-proof filename by prefixing a UUID while preserving
    the original name and extension for readability.

    Example:
        "crash_log.txt" -> "3f2a9c1b-crash_log.txt"
    """
    safe_original = Path(original_filename).name  # strips any path traversal
    unique_prefix = uuid.uuid4().hex[:12]
    return f"{unique_prefix}-{safe_original}"


def save_file_to_disk(filename: str, contents: bytes) -> Path:
    """
    Save raw file contents to the configured upload directory.

    Args:
        filename: Safe filename to save as (use build_safe_filename first).
        contents: Raw file bytes.

    Returns:
        The full path where the file was saved.
    """
    destination = settings.UPLOAD_DIR / filename
    destination.write_bytes(contents)
    logger.info("Saved uploaded file to %s", destination)
    return destination
