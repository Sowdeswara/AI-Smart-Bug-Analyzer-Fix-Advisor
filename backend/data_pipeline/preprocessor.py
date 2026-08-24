"""
preprocessor.py

Merge-and-clean stage that sits between dataset loading and chunking.

Responsibilities (and nothing else):
    1. Merge title + description + raw_comments into a single
       ``combined_text`` string per bug report.
    2. Clean the merged text using the existing ``clean_text`` pipeline.
    3. Validate records — drop those with empty or near-empty text.
    4. Report counts (loaded, processed, dropped) for auditability.
    5. Optionally export the normalized-and-cleaned dataset to CSV or
       JSON for offline debugging / inspection.

This module does NOT generate embeddings, interact with a vector store,
or perform chunking.  Those are handled by downstream pipeline stages.
"""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from data_pipeline.schemas import ProcessedBugReport, UnifiedBugReport
from preprocessing.text_cleaner import clean_text
from utils.logger import get_logger

logger = get_logger(__name__)

# Minimum character count for combined_text after cleaning.  Reports
# shorter than this are considered too sparse to be useful for RAG
# retrieval and are dropped.
_MIN_TEXT_LENGTH = 20


# ---------------------------------------------------------------------------
# Text merging
# ---------------------------------------------------------------------------

def build_combined_text(report: UnifiedBugReport) -> str:
    """
    Merge a bug report's text fields into a single labelled string.

    Produces a format similar to the existing ``build_combined_text`` in
    ``preprocessing/text_cleaner.py``, adapted for the pipeline schema.

    Example output::

        [TITLE] NullPointerException in HttpClient on timeout
        [DESCRIPTION] When the connection times out …
        [COMMENT 1] I can reproduce this on Linux …
        [COMMENT 2] Patch submitted in PR #1234 …
    """
    sections: List[str] = []

    if report.title and report.title.strip():
        sections.append(f"[TITLE] {report.title.strip()}")

    if report.description and report.description.strip():
        sections.append(f"[DESCRIPTION] {report.description.strip()}")

    for idx, comment in enumerate(report.raw_comments, start=1):
        if comment and comment.strip():
            # Avoid duplicating the description if it was also stored as
            # the first comment (common in Bugzilla exports).
            if idx == 1 and comment.strip() == (report.description or "").strip():
                continue
            sections.append(f"[COMMENT {idx}] {comment.strip()}")

    return "\n\n".join(sections)


# ---------------------------------------------------------------------------
# Preprocessing (merge → clean → validate)
# ---------------------------------------------------------------------------

def preprocess_reports(
    reports: List[UnifiedBugReport],
) -> List[ProcessedBugReport]:
    """
    Transform a list of normalized bug reports into preprocessed records
    ready for chunking.

    For each report:
        1. Build ``combined_text`` from title + description + comments.
        2. Clean it with the project's standard ``clean_text`` pipeline.
        3. Drop the record if the cleaned text is shorter than
           ``_MIN_TEXT_LENGTH``.

    Args:
        reports: Normalized ``UnifiedBugReport`` instances (from any
            dataset adapter).

    Returns:
        A list of ``ProcessedBugReport`` instances ready for the chunker.
    """
    processed: List[ProcessedBugReport] = []
    dropped = 0

    for report in reports:
        raw_text = build_combined_text(report)
        cleaned = clean_text(raw_text)

        if len(cleaned) < _MIN_TEXT_LENGTH:
            logger.debug(
                "Dropping %s: combined_text too short (%d chars).",
                report.bug_id,
                len(cleaned),
            )
            dropped += 1
            continue

        processed.append(ProcessedBugReport(
            bug_id=report.bug_id,
            source=report.source,
            combined_text=cleaned,
            metadata=_build_metadata(report),
        ))

    logger.info(
        "Preprocessor: %d reports in -> %d processed, %d dropped "
        "(min length = %d chars).",

        len(reports),
        len(processed),
        dropped,
        _MIN_TEXT_LENGTH,
    )
    return processed


# ---------------------------------------------------------------------------
# Metadata extraction
# ---------------------------------------------------------------------------

def _build_metadata(report: UnifiedBugReport) -> Dict[str, str]:
    """
    Extract the schema fields that should be preserved as ChromaDB
    metadata for retrieval-time filtering.

    All values are coerced to strings so they are compatible with
    ChromaDB's metadata constraints.
    """
    return {
        "bug_id": report.bug_id,
        "source": report.source,
        "product": report.product,
        "component": report.component,
        "title": report.title,
        "status": report.status,
        "resolution": report.resolution,
        "severity": report.severity,
        "priority": report.priority,
        "created_at": report.created_at or "",
        "updated_at": report.updated_at or "",
        "platform": report.platform,
    }


# ---------------------------------------------------------------------------
# Optional intermediate export (for debugging / inspection)
# ---------------------------------------------------------------------------

def export_normalized(
    preprocessed: List[ProcessedBugReport],
    output_path: Path,
) -> Path:
    """
    Write the preprocessed records to a file for offline debugging.

    The output format is chosen based on the file extension of
    ``output_path`` (``.csv`` or ``.json``).

    Args:
        preprocessed: Output of ``preprocess_reports``.
        output_path:  Destination file path (parent dirs created
            automatically).

    Returns:
        The resolved output path.

    Raises:
        ValueError: If the extension is not ``.csv`` or ``.json``.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    extension = output_path.suffix.lower()

    if extension == ".json":
        _export_json(preprocessed, output_path)
    elif extension == ".csv":
        _export_csv(preprocessed, output_path)
    else:
        raise ValueError(
            f"Unsupported export format '{extension}'. Use '.csv' or '.json'."
        )

    logger.info(
        "Exported %d preprocessed records to '%s'.",
        len(preprocessed),
        output_path,
    )
    return output_path


def _export_json(
    preprocessed: List[ProcessedBugReport],
    output_path: Path,
) -> None:
    """Write preprocessed records as a JSON array."""
    data = [record.model_dump() for record in preprocessed]
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)


def _export_csv(
    preprocessed: List[ProcessedBugReport],
    output_path: Path,
) -> None:
    """
    Write preprocessed records as a flat CSV.

    Metadata fields are flattened into top-level columns prefixed with
    ``meta_`` to keep the CSV readable.
    """
    if not preprocessed:
        # Write an empty file with no headers.
        output_path.write_text("", encoding="utf-8")
        return

    # Build flat rows: top-level fields + flattened metadata.
    flat_rows: List[Dict[str, str]] = []
    for record in preprocessed:
        row: Dict[str, str] = {
            "bug_id": record.bug_id,
            "source": record.source,
            "combined_text": record.combined_text,
        }
        for key, value in record.metadata.items():
            row[f"meta_{key}"] = str(value)
        flat_rows.append(row)

    fieldnames = list(flat_rows[0].keys())

    with open(output_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(flat_rows)
