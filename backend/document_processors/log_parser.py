"""
log_parser.py

Extracts plain text from .log files using Python's built-in file I/O.

Log files are treated the same as plain text for extraction purposes at
this phase (no structured log parsing, timestamp splitting, or severity
filtering yet - that belongs to a future Log Analysis Agent milestone).
Encoding fallback mirrors txt_parser.py since log files are especially
prone to mixed/non-UTF-8 encodings depending on the source system.
"""

from pathlib import Path

from document_processors.base_parser import BaseDocumentParser, DocumentParsingError
from utils.logger import get_logger

logger = get_logger(__name__)


class LOGParser(BaseDocumentParser):
    """Parser for extracting plain text from .log files."""

    supported_extension = ".log"

    def extract_text(self, file_path: Path) -> str:
        self.validate_file_exists(file_path)

        try:
            try:
                extracted_text = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                logger.warning(
                    "UTF-8 decoding failed for '%s', falling back to latin-1",
                    file_path.name,
                )
                extracted_text = file_path.read_text(encoding="latin-1")

            extracted_text = extracted_text.strip()
            logger.info(
                "Extracted %d characters from LOG '%s'",
                len(extracted_text),
                file_path.name,
            )
            return extracted_text

        except Exception as exc:  # noqa: BLE001 - convert any parsing failure to a domain error
            logger.error("Failed to read LOG '%s': %s", file_path.name, exc)
            raise DocumentParsingError(
                f"Could not extract text from LOG '{file_path.name}': {exc}"
            ) from exc
