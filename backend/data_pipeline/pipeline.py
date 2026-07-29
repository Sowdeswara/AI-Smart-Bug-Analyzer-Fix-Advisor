"""
pipeline.py

The main orchestrator for the Historical Defect Knowledge Base ingestion
pipeline.

Coordinates the flow of data across all stages:
    1. Loading raw data via Dataset Adapters
    2. Merging, deduplicating, and validating via Merge stage
    3. Cleaning and normalizing via Preprocessor
    4. Splitting into overlapping windows via Chunker
    5. Generating embeddings and storing in ChromaDB via Embedder

Provides a single ``run_pipeline`` entrypoint that collects statistics
and optionally exports an intermediate dataset for debugging.
"""

import time
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Optional

from data_pipeline.chunker import chunk_reports
from data_pipeline.dataset_adapters.adapter_factory import get_adapter
from data_pipeline.embedder import EmbeddingManager
from data_pipeline.merge_datasets import MergeResult, merge_reports
from data_pipeline.preprocessor import export_normalized, preprocess_reports
from data_pipeline.schemas import UnifiedBugReport
from utils.logger import get_logger

logger = get_logger(__name__)


def run_pipeline(
    datasets: Dict[str, Path],
    export_intermediate_path: Optional[Path] = None,
) -> Dict[str, object]:
    """
    Execute the full data ingestion pipeline.

    Args:
        datasets: A dictionary mapping source names (e.g. ``"mozilla"``,
            ``"apache"``, ``"eclipse"``, ``"generic"``) to their local
            dataset file paths.
        export_intermediate_path: If provided, the cleaned/normalized
            data will be exported to this file (JSON or CSV) before
            chunking and embedding.

    Returns:
        A dictionary containing execution statistics (records loaded,
        merged, dropped, chunked, and stored).
    """
    logger.info("=== Starting Data Ingestion Pipeline ===")
    start_time = time.perf_counter()
    stats: Dict[str, object] = {
        "datasets_configured": len(datasets),
        "datasets_loaded": 0,
        "raw_records_loaded": 0,
        # Merge stats are injected below.
        "records_preprocessed": 0,
        "records_dropped": 0,
        "chunks_generated": 0,
        "chunks_stored": 0,
    }

    # ------------------------------------------------------------------
    # Stage 1: Load and normalize (Adapters)
    #
    # Collect outputs into a dict keyed by adapter label so that the
    # merge stage can track provenance.
    # ------------------------------------------------------------------
    report_groups: Dict[str, List[UnifiedBugReport]] = {}

    for source_name, file_path in datasets.items():
        logger.info(
            "Loading '%s' dataset from '%s'...", source_name, file_path
        )
        try:
            adapter = get_adapter(source_name)
            reports = adapter.load(file_path)

            report_groups[source_name] = reports
            stats["datasets_loaded"] = int(stats["datasets_loaded"]) + 1
            stats["raw_records_loaded"] = (
                int(stats["raw_records_loaded"]) + len(reports)
            )
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Failed to load dataset '%s': %s", source_name, exc
            )
            # Continue loading other datasets even if one fails.

    if not report_groups:
        logger.warning("No records were loaded. Aborting pipeline.")
        return stats

    # ------------------------------------------------------------------
    # Stage 2: Merge (Deduplicate + Validate)
    # ------------------------------------------------------------------
    logger.info("Merging records from %d adapter(s)...", len(report_groups))
    merge_result: MergeResult = merge_reports(report_groups)

    # Inject merge stats into pipeline stats.
    stats["merge"] = asdict(merge_result.stats)

    all_merged_reports = merge_result.reports

    if not all_merged_reports:
        logger.warning(
            "No records remain after merge stage. Aborting pipeline."
        )
        return stats

    # ------------------------------------------------------------------
    # Stage 3: Preprocess (Clean & Normalize text)
    # ------------------------------------------------------------------
    logger.info("Preprocessing %d records...", len(all_merged_reports))
    preprocessed_records = preprocess_reports(all_merged_reports)

    stats["records_preprocessed"] = len(preprocessed_records)
    stats["records_dropped"] = (
        merge_result.stats.total_merged - len(preprocessed_records)
    )

    if not preprocessed_records:
        logger.warning(
            "All records were dropped during preprocessing. Aborting."
        )
        return stats

    # ------------------------------------------------------------------
    # Optional Stage: Export intermediate data
    # ------------------------------------------------------------------
    if export_intermediate_path:
        logger.info(
            "Exporting intermediate data to '%s'...",
            export_intermediate_path,
        )
        try:
            export_normalized(preprocessed_records, export_intermediate_path)
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to export intermediate data: %s", exc)

    # ------------------------------------------------------------------
    # Stage 4: Chunking
    # ------------------------------------------------------------------
    logger.info(
        "Chunking %d preprocessed records...", len(preprocessed_records)
    )
    chunks = chunk_reports(preprocessed_records)
    stats["chunks_generated"] = len(chunks)

    if not chunks:
        logger.warning("No chunks were generated. Aborting.")
        return stats

    # ------------------------------------------------------------------
    # Stage 5: Embedding & Storage
    # ------------------------------------------------------------------
    logger.info("Embedding and storing %d chunks...", len(chunks))
    embedder = EmbeddingManager()
    stored_count = embedder.store_chunks(chunks)
    stats["chunks_stored"] = stored_count

    elapsed = time.perf_counter() - start_time
    logger.info(
        "=== Data Ingestion Pipeline Complete in %.2fs ===", elapsed
    )
    logger.info("Pipeline Stats: %s", stats)

    return stats
