"""
adapter_factory.py

Maps data-source names to the appropriate dataset adapter and exposes a
single ``get_adapter`` function used by the pipeline orchestrator.

To add support for a new bug-tracker dataset in the future:
    1. Create a new adapter class in dataset_adapters/ that extends
       BaseDatasetAdapter and implements ``load``.
    2. Add one entry to the ``_ADAPTERS`` dictionary below.

No other code needs to change.
"""

from typing import Dict, List

from data_pipeline.dataset_adapters.apache_adapter import ApacheAdapter
from data_pipeline.dataset_adapters.base_adapter import (
    BaseDatasetAdapter,
    DatasetLoadError,
)
from data_pipeline.dataset_adapters.eclipse_adapter import EclipseAdapter
from data_pipeline.dataset_adapters.generic_adapter import GenericAdapter
from data_pipeline.dataset_adapters.mozilla_adapter import MozillaAdapter
from utils.logger import get_logger

logger = get_logger(__name__)

# Registry mapping source name → adapter instance.
# Extend this dictionary to support additional data sources.
_ADAPTERS: Dict[str, BaseDatasetAdapter] = {
    "mozilla": MozillaAdapter(),
    "apache": ApacheAdapter(),
    "eclipse": EclipseAdapter(),
    "generic": GenericAdapter(),
}


def get_adapter(source_name: str) -> BaseDatasetAdapter:
    """
    Look up the adapter instance registered for a given source name.

    Args:
        source_name: Data-source identifier, e.g. ``"mozilla"``.

    Returns:
        The ``BaseDatasetAdapter`` instance that handles this source.

    Raises:
        DatasetLoadError: If no adapter is registered for the source name.
    """
    source_name = source_name.lower().strip()
    
    if source_name.startswith("generic_"):
        adapter = _ADAPTERS.get("generic")
    else:
        adapter = _ADAPTERS.get(source_name)

    if adapter is None:
        available = ", ".join(sorted(_ADAPTERS.keys()))
        raise DatasetLoadError(
            f"No adapter registered for source '{source_name}'. "
            f"Available sources: {available}"
        )

    return adapter


def list_available_sources() -> List[str]:
    """Return a sorted list of all registered source names."""
    return sorted(_ADAPTERS.keys())
