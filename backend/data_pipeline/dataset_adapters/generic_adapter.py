"""
generic_adapter.py

Dataset adapter for generic research and Kaggle bug report datasets.

Unlike the source-specific adapters (Mozilla, Apache, Eclipse) which
assume all records belong to a single source, this adapter is designed
for multi-project datasets like the Kaggle "Long Lived Bug Prediction"
CSV, where each row may belong to a different project (Mozilla, Eclipse,
GCC, etc.).

Key differences from the source-specific adapters:
    - Contains a SUPERSET of all known column-name variants so it can
      handle Bugzilla exports, Kaggle research datasets, and Mendeley
      datasets without modification.
    - Auto-detects the ``source`` for each record from a project/product
      column (e.g. ``product_name``), falling back to a configurable
      ``source_override`` or ``"generic"`` if no mapping matches.
    - Bug IDs are prefixed with the resolved source name per record
      (e.g. ``mozilla-12345``, ``eclipse-67890``).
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
# Column-name mapping: semantic field -> ordered list of known name variants.
#
# This is a SUPERSET combining:
#   - Standard Bugzilla DB column names
#   - Bugzilla REST API names
#   - Kaggle "Long Lived Bug Prediction" column names
#   - Mendeley Eclipse dataset column names
#   - Generic fallbacks
#
# The adapter uses the FIRST variant that exists in the actual data.
# ---------------------------------------------------------------------------

_FIELD_CANDIDATES: Dict[str, List[str]] = {
    "bug_id": [
        "bug_id", "id", "Bug ID", "bugid", "issue_id", "Issue ID",
        "bug_number", "ID",
    ],
    "product": [
        "product", "Product", "product_name", "project", "Project",
    ],
    "component": [
        "component", "Component", "component_name", "sub_component",
    ],
    "title": [
        "short_desc", "summary", "Summary", "short_description",
        "title", "Title", "bug_summary", "issue_title", "subject",
        "Subject",
    ],
    "description": [
        "description", "Description", "long_desc", "long_description",
        "full_description", "body", "desc", "comment0",
        "initial_description",
    ],
    "status": [
        "bug_status", "status", "Status", "status_category",
        "issue_status", "state", "State", "bug_state",
    ],
    "resolution": [
        "resolution", "Resolution", "resolution_category",
        "resolution_type",
    ],
    "severity": [
        "bug_severity", "severity", "Severity", "severity_category",
        "importance", "issue_type", "type", "Type",
    ],
    "priority": [
        "priority", "Priority", "issue_priority",
    ],
    "created_at": [
        "creation_ts", "creation_time", "Creation time", "created",
        "Created", "opened", "creation_date", "date_created",
        "opendate", "open_date", "created_date",
    ],
    "updated_at": [
        "delta_ts", "last_change_time", "Last change time", "updated",
        "Updated", "changed", "modified", "last_modified",
        "last_updated", "modified_date", "update_date",
    ],
    "platform": [
        "rep_platform", "platform", "Platform", "op_sys", "Op sys",
        "OS", "os", "hardware", "environment", "Environment",
    ],
}

# ---------------------------------------------------------------------------
# Product-name -> source mapping for auto-detection.
# Keys are lowercased product names found in the dataset;
# values are the canonical source identifiers used in bug_id prefixes.
# ---------------------------------------------------------------------------

_PRODUCT_SOURCE_MAP: Dict[str, str] = {
    "mozilla": "mozilla",
    "firefox": "mozilla",
    "thunderbird": "mozilla",
    "core": "mozilla",
    "bugzilla": "mozilla",
    "eclipse": "eclipse",
    "jdt": "eclipse",
    "pde": "eclipse",
    "cdt": "eclipse",
    "platform": "eclipse",
    "apache": "apache",
    "http server": "apache",
    "httpd": "apache",
    "tomcat": "apache",
    # Research datasets often use these exact product names:
    "gcc": "gcc",
    "gnome": "gnome",
    "freedesktop": "freedesktop",
    "winehq": "winehq",
    "libre office": "libreoffice",
    "libreoffice": "libreoffice",
}


class GenericAdapter(BaseDatasetAdapter):
    """
    Adapter for generic research and Kaggle bug report datasets.

    Supports both CSV and JSON file formats.  On load, the adapter:
        1. Detects the format from the file extension.
        2. Reads all records into a list of dicts.
        3. Inspects the first record to discover which column-name
           variants are present and builds a resolved mapping.
        4. Normalizes each record into a ``UnifiedBugReport``, resolving
           the ``source`` per-record from a product/project column.
        5. Logs and skips records that are malformed (missing bug ID).

    Args (on ``load``):
        file_path:       Path to the dataset file.
        source_override: If provided, forces all records to use this
                         source name instead of auto-detecting.
    """

    source_name: str = "generic"

    def __init__(self, source_override: Optional[str] = None) -> None:
        super().__init__()
        self._source_override = source_override

    # --- Public interface ---------------------------------------------------

    def load(
        self,
        file_path: Path,
        source_override: Optional[str] = None,
    ) -> List[UnifiedBugReport]:
        """
        Load a generic dataset file and return normalized bug reports.

        Args:
            file_path:       Path to a ``.csv`` or ``.json`` dataset file.
            source_override: If provided, forces all records to use this
                source name.  Overrides the instance-level default.

        Returns:
            A list of ``UnifiedBugReport`` instances.

        Raises:
            DatasetLoadError: If the file is missing, empty, or in an
                unsupported format.
        """
        effective_override = source_override or self._source_override

        self.validate_file_exists(file_path)
        raw_records = self._read_file(file_path)

        if not raw_records:
            logger.warning(
                "Generic dataset at '%s' contains no records.", file_path
            )
            return []

        # Discover which column names are actually present.
        resolved_map = self._resolve_columns(raw_records[0])
        logger.info(
            "Generic adapter resolved columns: %s",
            {k: v for k, v in resolved_map.items() if v is not None},
        )

        # Identify the product column for per-record source detection.
        product_col = resolved_map.get("product")

        reports: List[UnifiedBugReport] = []
        skipped = 0
        source_counts: Dict[str, int] = {}

        for row_idx, record in enumerate(raw_records):
            try:
                report = self._normalize(
                    record, resolved_map, product_col, effective_override,
                )
                if report is not None:
                    reports.append(report)
                    source_counts[report.source] = (
                        source_counts.get(report.source, 0) + 1
                    )
                else:
                    skipped += 1
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Generic adapter: skipping row %d due to error: %s",
                    row_idx,
                    exc,
                )
                skipped += 1

        logger.info(
            "Generic adapter: loaded %d reports, skipped %d malformed "
            "records from '%s'. Source breakdown: %s",
            len(reports),
            skipped,
            file_path.name,
            source_counts,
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
            f"Unsupported file format '{extension}' for Generic adapter. "
            f"Expected '.csv' or '.json'."
        )

    @staticmethod
    def _read_csv(file_path: Path) -> List[Dict[str, Any]]:
        """Read a CSV file with automatic header detection."""
        # Real-world Bugzilla exports can have very large fields
        # (Comments, History columns may exceed 128KB per cell).
        csv.field_size_limit(10 ** 7)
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
        Read a JSON file.  Accepts a top-level JSON array or a dict
        with a recognizable array key.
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
                f"recognizable array key."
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
        candidate list.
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

    # --- Source detection ---------------------------------------------------

    @staticmethod
    def _detect_source(product_value: str) -> str:
        """
        Map a product/project name to a canonical source identifier.

        Performs a case-insensitive lookup against ``_PRODUCT_SOURCE_MAP``.
        Returns ``"generic"`` if no mapping matches.
        """
        if not product_value:
            return "generic"

        normalized = product_value.strip().lower()

        # Direct match.
        if normalized in _PRODUCT_SOURCE_MAP:
            return _PRODUCT_SOURCE_MAP[normalized]

        # Substring match for compound product names
        # (e.g. "Mozilla Core" -> "mozilla").
        for key, source in _PRODUCT_SOURCE_MAP.items():
            if key in normalized:
                return source

        return "generic"

    # --- Normalization ------------------------------------------------------

    def _normalize(
        self,
        record: Dict[str, Any],
        col_map: Dict[str, Optional[str]],
        product_col: Optional[str],
        source_override: Optional[str],
    ) -> Optional[UnifiedBugReport]:
        """
        Convert a single raw record dict into a ``UnifiedBugReport``.

        Resolves the ``source`` per-record using:
            1. ``source_override`` if explicitly provided.
            2. Auto-detection from the product/project column.
            3. Falls back to ``"generic"``.

        Returns ``None`` (and logs a warning) if the record has no
        usable bug ID.
        """
        raw_id = self._get_field(record, col_map, "bug_id")
        if not raw_id:
            logger.warning(
                "Generic adapter: skipping record with no bug ID. "
                "Available keys: %s",
                list(record.keys())[:10],
            )
            return None

        # Resolve source.
        product_value = ""
        if product_col is not None:
            product_value = self._safe_str(record.get(product_col))

        if source_override:
            source = source_override
        else:
            source = self._detect_source(product_value)

        bug_id = f"{source}-{raw_id}"

        # Build raw_comments from description.
        description = self._get_field(record, col_map, "description")
        raw_comments: List[str] = []
        if description:
            raw_comments.append(description)

        return UnifiedBugReport(
            bug_id=bug_id,
            source=source,
            product=product_value or self._get_field(record, col_map, "product"),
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
