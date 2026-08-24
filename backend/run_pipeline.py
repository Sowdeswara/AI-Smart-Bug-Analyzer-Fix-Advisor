#!/usr/bin/env python3
"""
run_pipeline.py

Command-line interface for the Historical Defect Knowledge Base
data ingestion pipeline.

Usage examples:
    # Run using dataset paths configured in .env / config.py
    python run_pipeline.py

    # Override specific dataset paths via CLI
    python run_pipeline.py --mozilla ./data/my_mozilla_bugs.json

    # Ingest a Kaggle / generic research dataset
    python run_pipeline.py --generic ./data/long_lived_bug_prediction.csv

    # Combine Bugzilla + Kaggle datasets
    python run_pipeline.py --mozilla ./data/mozilla_bugs.json --generic ./data/kaggle.csv

    # Run and export the intermediate cleaned/normalized dataset for debugging
    python run_pipeline.py --export ./data/debug_normalized.csv
"""

import argparse
import sys
from pathlib import Path

# Add backend directory to path so absolute imports work when run as script
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import settings
from data_pipeline.dataset_adapters.adapter_factory import list_available_sources
from data_pipeline.pipeline import run_pipeline
from utils.logger import get_logger

logger = get_logger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the AI Bug Analyzer Data Ingestion Pipeline.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--mozilla",
        type=str,
        help="Path to the Mozilla Bugzilla dataset (JSON or CSV).",
    )
    parser.add_argument(
        "--apache",
        type=str,
        help="Path to the Apache Bugzilla dataset (JSON or CSV).",
    )
    parser.add_argument(
        "--eclipse",
        type=str,
        help="Path to the Eclipse Bugzilla dataset (JSON or CSV).",
    )
    parser.add_argument(
        "--generic",
        type=str,
        nargs="+",
        help=(
            "Path(s) to generic / Kaggle research datasets (CSV or JSON). "
            "Records are auto-tagged with their source based on the "
            "product_name column."
        ),
    )
    parser.add_argument(
        "--export",
        type=str,
        help="Path to export the intermediate normalized data (CSV or JSON).",
    )

    return parser.parse_args()


def _resolve_dataset(
    cli_value: str | None,
    config_value: Path | None,
    label: str,
) -> Path | None:
    """
    Resolve a dataset path from CLI arg or config setting.

    Returns the resolved ``Path`` or ``None`` if neither is set.
    Exits with a clear error if the resolved path does not exist.
    """
    raw_path = cli_value or (str(config_value) if config_value else None)
    if not raw_path:
        return None

    resolved = Path(raw_path)
    if not resolved.exists() or not resolved.is_file():
        logger.error(
            "Dataset file for '%s' not found: %s",
            label,
            resolved.absolute(),
        )
        sys.exit(1)

    return resolved


def main() -> None:
    args = parse_args()

    # Build the datasets dictionary. CLI arguments override config settings.
    datasets = {}

    mozilla_path = _resolve_dataset(
        args.mozilla, settings.MOZILLA_DATASET_PATH, "mozilla"
    )
    if mozilla_path:
        datasets["mozilla"] = mozilla_path

    apache_path = _resolve_dataset(
        args.apache, settings.APACHE_DATASET_PATH, "apache"
    )
    if apache_path:
        datasets["apache"] = apache_path

    eclipse_path = _resolve_dataset(
        args.eclipse, settings.ECLIPSE_DATASET_PATH, "eclipse"
    )
    if eclipse_path:
        datasets["eclipse"] = eclipse_path

    if args.generic:
        for i, raw_path in enumerate(args.generic):
            resolved = _resolve_dataset(raw_path, None, f"generic_{i}")
            if resolved:
                datasets[f"generic_{i}"] = resolved
    else:
        generic_path = _resolve_dataset(
            None, settings.GENERIC_DATASET_PATH, "generic"
        )
        if generic_path:
            datasets["generic"] = generic_path

    if not datasets:
        logger.error(
            "No datasets configured. Please specify at least one dataset "
            "path via CLI flags (e.g. --mozilla, --generic) or in your "
            ".env file. Available sources: %s",
            ", ".join(list_available_sources()),
        )
        sys.exit(1)

    export_path = Path(args.export) if args.export else None

    # Run the pipeline
    try:
        run_pipeline(datasets=datasets, export_intermediate_path=export_path)
    except Exception as exc:
        logger.exception(
            "Pipeline failed with an unhandled exception: %s", exc
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
