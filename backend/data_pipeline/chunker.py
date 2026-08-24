"""
chunker.py

Splits preprocessed bug reports into overlapping text chunks using
LangChain's ``RecursiveCharacterTextSplitter``.

Each chunk carries full metadata (including ``chunk_index`` and the
original ``bug_id``) so downstream stages can embed and store them
without losing traceability back to the source record.
"""

from typing import Any, Dict, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings
from data_pipeline.schemas import ProcessedBugReport
from utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Splitter factory
# ---------------------------------------------------------------------------

def _create_splitter() -> RecursiveCharacterTextSplitter:
    """
    Build a ``RecursiveCharacterTextSplitter`` configured from the
    application settings (``CHUNK_SIZE`` and ``CHUNK_OVERLAP``).

    Default separators split on paragraph breaks first, then sentence
    boundaries, then words, then characters — giving the most
    semantically coherent chunks possible.
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
        is_separator_regex=False,
    )


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunk_reports(
    preprocessed: List[ProcessedBugReport],
) -> List[Dict[str, Any]]:
    """
    Split each preprocessed bug report's ``combined_text`` into
    overlapping chunks.

    Args:
        preprocessed: Output of ``preprocess_reports`` — a list of
            ``ProcessedBugReport`` instances.

    Returns:
        A flat list of chunk dicts, each containing:

        - ``chunk_id``    – globally unique ID
          (``"{bug_id}-chunk-{index}"``).
        - ``text``        – the chunk text.
        - ``chunk_index`` – zero-based position within the parent
          report.
        - ``metadata``    – the report's metadata dict augmented with
          ``bug_id``, ``chunk_index``, and ``total_chunks``.
    """
    splitter = _create_splitter()
    all_chunks: List[Dict[str, Any]] = []
    empty_reports = 0

    for record in preprocessed:
        texts = splitter.split_text(record.combined_text)

        if not texts:
            empty_reports += 1
            logger.debug(
                "Chunker: no chunks produced for %s (text length = %d).",
                record.bug_id,
                len(record.combined_text),
            )
            continue

        total_chunks = len(texts)

        for idx, chunk_text in enumerate(texts):
            chunk_metadata = {
                **record.metadata,
                "bug_id": record.bug_id,
                "chunk_index": idx,
                "total_chunks": total_chunks,
            }

            all_chunks.append({
                "chunk_id": f"{record.bug_id}-chunk-{idx}",
                "text": chunk_text,
                "chunk_index": idx,
                "metadata": chunk_metadata,
            })

    logger.info(
        "Chunker: %d reports -> %d chunks (chunk_size=%d, overlap=%d). "
        "%d reports produced no chunks.",

        len(preprocessed),
        len(all_chunks),
        settings.CHUNK_SIZE,
        settings.CHUNK_OVERLAP,
        empty_reports,
    )
    return all_chunks
