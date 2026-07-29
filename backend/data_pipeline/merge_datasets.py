"""
merge_datasets.py

Dedicated merge stage that sits between dataset adapter loading and
the preprocessing stage.

Responsibilities:
    1. Combine ``UnifiedBugReport`` outputs from ALL adapters into a
       single collection.
    2. Deduplicate records using a configurable strategy — the default
       key is ``(source, bug_id)``.  If the same bug appears in both a
       Bugzilla export and the Kaggle dataset, the first occurrence
       wins.  The strategy is pluggable via ``dedup_key_fn``.
    3. Validate mandatory fields — every record must have a non-empty
       ``bug_id`` and ``source``.  Records failing validation are logged
       and dropped.  Records with empty title AND description are warned
       about but still passed through.
    4. Generate and log ingestion statistics via a typed ``MergeStats``
       dataclass.

This module does NOT clean text, generate embeddings, or interact with
a vector store.  Those are handled by downstream pipeline stages.
"""

import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from data_pipeline.schemas import UnifiedBugReport
from utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Deduplication strategy type
# ---------------------------------------------------------------------------

#: A callable that takes a ``UnifiedBugReport`` and returns a hashable
#: key used for deduplication.  Two records with the same key are
#: considered duplicates.
DedupKeyFn = Callable[[UnifiedBugReport], tuple]


def default_dedup_key(report: UnifiedBugReport) -> Tuple[str, str]:
    """Default deduplication key: ``(source, bug_id)``."""
    return (report.source, report.bug_id)


# ---------------------------------------------------------------------------
# Typed statistics
# ---------------------------------------------------------------------------

@dataclass
class MergeStats:
    """
    Typed container for merge-stage statistics.

    Every field has a sensible default so callers can construct a
    partial instance when testing.
    """

    per_source: Dict[str, int] = field(default_factory=dict)
    """Number of records received per record-level ``source`` value."""

    sources_processed: int = 0
    """Number of distinct adapter groups (input dict keys) that were
    processed."""

    total_input: int = 0
    """Total records received across all sources before any filtering."""

    invalid_skipped: int = 0
    """Records dropped because mandatory fields were missing."""

    duplicates_removed: int = 0
    """Records dropped because another record with the same dedup key
    was already present."""

    content_warnings: int = 0
    """Records where both ``title`` and ``description`` were empty.
    These records are NOT dropped — they pass through — but a warning
    is logged so operators can investigate data quality."""

    total_merged: int = 0
    """Final count of records after deduplication and validation."""

    merge_time_seconds: float = 0.0
    """Wall-clock time spent in the merge stage (seconds)."""


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class MergeResult:
    """
    Container for the output of the merge operation.

    Attributes:
        reports: The deduplicated, validated list of bug reports ready
                 for preprocessing.
        stats:   Typed ``MergeStats`` instance summarising the merge.
    """

    reports: List[UnifiedBugReport] = field(default_factory=list)
    stats: MergeStats = field(default_factory=MergeStats)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def merge_reports(
    report_groups: Dict[str, List[UnifiedBugReport]],
    dedup_key_fn: Optional[DedupKeyFn] = None,
) -> MergeResult:
    """
    Combine, deduplicate, and validate bug reports from multiple sources.

    Args:
        report_groups: A dictionary mapping a label (typically the
            source or adapter name, e.g. ``"mozilla"``, ``"generic"``)
            to the list of ``UnifiedBugReport`` instances produced by
            that adapter.  The dict key is the *adapter* label, not
            necessarily the record-level ``source`` field (the generic
            adapter may produce records with different sources).
        dedup_key_fn: Optional callable that extracts a hashable key
            from a ``UnifiedBugReport`` for deduplication.  Defaults to
            ``default_dedup_key`` which returns ``(source, bug_id)``.

    Returns:
        A ``MergeResult`` containing the cleaned report list and
        detailed statistics.
    """
    start_time = time.perf_counter()
    key_fn = dedup_key_fn or default_dedup_key

    stats = MergeStats(
        sources_processed=len(report_groups),
    )

    # ------------------------------------------------------------------
    # Phase 1: Flatten all groups into a single stream and count
    # per-source inputs.
    # ------------------------------------------------------------------
    all_reports: List[UnifiedBugReport] = []
    for _label, reports in report_groups.items():
        all_reports.extend(reports)

    stats.total_input = len(all_reports)

    # Count per-source inputs (using the record-level source field).
    for report in all_reports:
        stats.per_source[report.source] = (
            stats.per_source.get(report.source, 0) + 1
        )

    logger.info(
        "Merge stage: received %d total records from %d adapter(s). "
        "Per-source breakdown: %s",
        stats.total_input,
        stats.sources_processed,
        stats.per_source,
    )

    # ------------------------------------------------------------------
    # Phase 2: Validate + Deduplicate.
    # ------------------------------------------------------------------
    seen: set = set()
    merged: List[UnifiedBugReport] = []

    for report in all_reports:
        # Validation: mandatory fields.
        if not report.bug_id or not report.bug_id.strip():
            logger.warning(
                "Merge: dropping record with empty bug_id (source=%s).",
                report.source,
            )
            stats.invalid_skipped += 1
            continue

        if not report.source or not report.source.strip():
            logger.warning(
                "Merge: dropping record with empty source (bug_id=%s).",
                report.bug_id,
            )
            stats.invalid_skipped += 1
            continue

        # Content quality warning (non-blocking).
        if not report.title.strip() and not report.description.strip():
            logger.warning(
                "Merge: record %s has empty title AND description. "
                "Record will still be processed but may produce "
                "low-quality chunks.",
                report.bug_id,
            )
            stats.content_warnings += 1

        # Deduplication via pluggable key function.
        dedup_key = key_fn(report)
        if dedup_key in seen:
            logger.debug(
                "Merge: removing duplicate with key %s.",
                dedup_key,
            )
            stats.duplicates_removed += 1
            continue

        seen.add(dedup_key)
        merged.append(report)

    stats.total_merged = len(merged)
    stats.merge_time_seconds = round(time.perf_counter() - start_time, 4)

    # ------------------------------------------------------------------
    # Phase 3: Log summary.
    # ------------------------------------------------------------------
    logger.info(
        "Merge stage complete in %.4fs: %d input -> %d merged "
        "(%d invalid skipped, %d duplicates removed, %d content warnings).",
        stats.merge_time_seconds,
        stats.total_input,
        stats.total_merged,
        stats.invalid_skipped,
        stats.duplicates_removed,
        stats.content_warnings,
    )

    return MergeResult(reports=merged, stats=stats)
