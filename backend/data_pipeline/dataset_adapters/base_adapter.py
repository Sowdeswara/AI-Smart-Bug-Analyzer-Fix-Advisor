"""
base_adapter.py

Defines the common interface that every dataset adapter must implement.

Each supported data source (Mozilla, Apache, Eclipse) has its own adapter
class that inherits from BaseDatasetAdapter and implements ``load``. This
keeps normalization logic isolated per source and makes it straightforward
to add support for new bug-tracker datasets later without touching any
existing adapter or the calling code.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

from utils.logger import get_logger

logger = get_logger(__name__)


class DatasetLoadError(Exception):
    """Raised when a dataset file cannot be read, parsed, or normalized."""


class BaseDatasetAdapter(ABC):
    """
    Abstract base class for all dataset adapters.

    Subclasses must override ``source_name`` and implement ``load``, which
    reads a local dataset file (CSV, JSON, etc.) and returns a list of
    ``UnifiedBugReport`` instances.  Each adapter is responsible for
    mapping its source-specific field names into the unified schema.
    """

    #: Short identifier for the data source, e.g. "mozilla". Must be overridden.
    source_name: str = ""

    @abstractmethod
    def load(self, file_path: Path) -> List:
        """
        Load a dataset file and return normalized bug reports.

        Args:
            file_path: Path to the local dataset file on disk.

        Returns:
            A list of ``UnifiedBugReport`` instances. Records that cannot
            be normalized are logged and skipped rather than aborting the
            entire load.

        Raises:
            DatasetLoadError: If the file cannot be read at all (missing,
                corrupt, unrecognized format).
        """
        raise NotImplementedError

    def validate_file_exists(self, file_path: Path) -> None:
        """Shared helper: ensure the dataset file exists before attempting to load it."""
        if not file_path.exists() or not file_path.is_file():
            raise DatasetLoadError(f"Dataset file not found: {file_path}")

    def _safe_str(self, value: object) -> str:
        """
        Coerce a value to a stripped string, returning ``""`` for None
        or NaN values.  Useful for normalizing optional CSV/JSON fields
        that may arrive as float('nan'), None, or unexpected types.
        """
        if value is None:
            return ""
        text = str(value).strip()
        if text.lower() == "nan":
            return ""
        return text
