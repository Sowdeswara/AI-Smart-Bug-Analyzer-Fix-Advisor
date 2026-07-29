"""
apache_adapter.py

Dataset adapter for Apache Bugzilla bug report data.

Reads a local CSV or JSON file containing Apache bug reports and
normalizes each record into a ``UnifiedBugReport``.  Column/field
names are NOT hard-coded — the adapter discovers available columns at
load time using a priority-ordered mapping of known name variants for
each semantic field.  Missing optional columns are silently tolerated;
records that lack a usable bug ID are logged and skipped.
"""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from data_pipeline.dataset_adapters.base_adapter import (
    BaseDatasetAdapter,
    DatasetLoadError,
)
from data_pipeline.schemas import UnifiedBugReport
from utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Column-name mapping: semantic field → ordered list of known name variants
# found across different Apache Bugzilla dataset exports / dumps.
# The adapter will use the FIRST variant that exists in the actual data.
# ---------------------------------------------------------------------------

_FIELD_CANDIDATES: Dict[str, List[str]] = {
    "bug_id":      ["bug_id", "id", "Bug ID", "issue_id", "Issue ID",
                    "bug_number", "ID"],
    "product":     ["product", "Product", "project", "Project"],
    "component":   ["component", "Component", "sub_component"],
    "title":       ["summary", "Summary", "short_desc", "title", "Title",
                    "short_description", "issue_title", "subject", "Subject"],
    "description": ["description", "Description", "long_desc", "body",
                    "full_description", "desc", "comment0", "initial_description"],
    "status":      ["bug_status", "status", "Status", "issue_status",
                    "state", "State"],
    "resolution":  ["resolution", "Resolution", "resolution_type"],
    "severity":    ["bug_severity", "severity", "Severity", "issue_type",
                    "type", "Type"],
    "priority":    ["priority", "Priority", "issue_priority"],
    "created_at":  ["creation_ts", "created", "Created", "opened",
                    "creation_date", "date_created", "opendate",
                    "created_date", "open_date"],
    "updated_at":  ["delta_ts", "last_change_time", "updated", "Updated",
                    "changed", "modified", "last_modified",
                    "last_updated", "modified_date"],
    "platform":    ["rep_platform", "platform", "Platform", "op_sys",
                    "OS", "os", "hardware", "environment", "Environment"],
}


class ApacheAdapter(BaseDatasetAdapter):
    """
    Adapter for locally downloaded Apache Bugzilla datasets.

    Supports both CSV and JSON file formats.  On load, the adapter:
        1. Detects the format from the file extension.
        2. Reads all records into a list of dicts.
        3. Inspects the first record to discover which column-name
           variants are present and builds a resolved mapping.
        4. Normalizes each record into a ``UnifiedBugReport``.
        5. Logs and skips records that are malformed (missing bug ID).
    """

    source_name: str = "apache"

    # --- Public interface ---------------------------------------------------

    def load(self, file_path: Path) -> List[UnifiedBugReport]:
        """
        Load an Apache dataset file and return normalized bug reports.

        Args:
            file_path: Path to a ``.csv`` or ``.json`` dataset file.

        Returns:
            A list of ``UnifiedBugReport`` instances.

        Raises:
            DatasetLoadError: If the file is missing, empty, or in an
                unsupported format.
        """
        self.validate_file_exists(file_path)
        raw_records = self._read_file(file_path)

        if not raw_records:
            logger.warning("Apache dataset at '%s' contains no records.", file_path)
            return []

        # Discover which column names are actually present.
        resolved_map = self._resolve_columns(raw_records[0])
        logger.info(
            "Apache adapter resolved columns: %s",
            {k: v for k, v in resolved_map.items() if v is not None},
        )

        reports: List[UnifiedBugReport] = []
        skipped = 0

        for row_idx, record in enumerate(raw_records):
            try:
                report = self._normalize(record, resolved_map)
                if report is not None:
                    reports.append(report)
                else:
                    skipped += 1
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Apache adapter: skipping row %d due to error: %s",
                    row_idx,
                    exc,
                )
                skipped += 1

        logger.info(
            "Apache adapter: loaded %d reports, skipped %d malformed records "
            "from '%s'.",
            len(reports),
            skipped,
            file_path.name,
        )
        return reports

    # --- File reading -------------------------------------------------------

    def _read_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """Read the dataset file and return a list of row dicts."""
        extension = file_path.suffix.lower()

        if extension == ".csv":
            return self._read_csv(file_path)
        if extension == ".json":
            return self._read_json(file_path)

        raise DatasetLoadError(
            f"Unsupported file format '{extension}' for Apache adapter. "
            f"Expected '.csv' or '.json'."
        )

    @staticmethod
    def _read_csv(file_path: Path) -> List[Dict[str, Any]]:
        """Read a CSV file with automatic header detection."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
                reader = csv.DictReader(fh)
                return list(reader)
        except Exception as exc:
            raise DatasetLoadError(
                f"Failed to read CSV file '{file_path}': {exc}"
            ) from exc

    @staticmethod
    def _read_json(file_path: Path) -> List[Dict[str, Any]]:
        """
        Read a JSON file.  Accepts either a top-level JSON array or a
        dict with a ``bugs`` key containing an array (common Bugzilla
        REST export shape).
        """
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
                data = json.load(fh)
        except Exception as exc:
            raise DatasetLoadError(
                f"Failed to read JSON file '{file_path}': {exc}"
            ) from exc

        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ("bugs", "results", "data", "records", "issues"):
                if key in data and isinstance(data[key], list):
                    return data[key]
            raise DatasetLoadError(
                f"JSON file '{file_path}' is a dict but contains no "
                f"recognizable array key (tried: bugs, results, data, "
                f"records, issues)."
            )

        raise DatasetLoadError(
            f"JSON file '{file_path}' has unexpected top-level type: "
            f"{type(data).__name__}."
        )

    # --- Column discovery ---------------------------------------------------

    @staticmethod
    def _resolve_columns(
        sample_record: Dict[str, Any],
    ) -> Dict[str, Optional[str]]:
        """
        Given the first record from the dataset, determine which actual
        column name maps to each semantic field by checking the ordered
        candidate list.  Returns a dict of ``{semantic_field: actual_col}``
        where ``actual_col`` is ``None`` if no candidate was found.
        """
        available = set(sample_record.keys())
        resolved: Dict[str, Optional[str]] = {}

        for field, candidates in _FIELD_CANDIDATES.items():
            match = None
            for candidate in candidates:
                if candidate in available:
                    match = candidate
                    break
            resolved[field] = match

        return resolved

    # --- Normalization ------------------------------------------------------

    def _normalize(
        self,
        record: Dict[str, Any],
        col_map: Dict[str, Optional[str]],
    ) -> Optional[UnifiedBugReport]:
        """
        Convert a single raw record dict into a ``UnifiedBugReport``.

        Returns ``None`` (and logs a warning) if the record has no usable
        bug ID — this is the only truly required field.
        """
        raw_id = self._get_field(record, col_map, "bug_id")
        if not raw_id:
            logger.warning(
                "Apache adapter: skipping record with no bug ID. "
                "Available keys: %s",
                list(record.keys())[:10],
            )
            return None

        bug_id = f"apache-{raw_id}"

        # Build raw_comments list from description or dedicated comments field.
        description = self._get_field(record, col_map, "description")
        raw_comments: List[str] = []
        if description:
            raw_comments.append(description)

        return UnifiedBugReport(
            bug_id=bug_id,
            source=self.source_name,
            product=self._get_field(record, col_map, "product"),
            component=self._get_field(record, col_map, "component"),
            title=self._get_field(record, col_map, "title"),
            description=description,
            status=self._get_field(record, col_map, "status"),
            resolution=self._get_field(record, col_map, "resolution"),
            severity=self._get_field(record, col_map, "severity"),
            priority=self._get_field(record, col_map, "priority"),
            created_at=self._get_field(record, col_map, "created_at") or None,
            updated_at=self._get_field(record, col_map, "updated_at") or None,
            platform=self._get_field(record, col_map, "platform"),
            raw_comments=raw_comments,
        )

    def _get_field(
        self,
        record: Dict[str, Any],
        col_map: Dict[str, Optional[str]],
        semantic_field: str,
    ) -> str:
        """
        Retrieve a field value from a record using the resolved column
        mapping.  Returns ``""`` if the column was not resolved or the
        value is missing / NaN.
        """
        col_name = col_map.get(semantic_field)
        if col_name is None:
            return ""
        return self._safe_str(record.get(col_name))
