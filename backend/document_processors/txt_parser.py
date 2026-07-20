"""
txt_parser.py

Extracts plain text from .txt files using Python's built-in file I/O.

Attempts UTF-8 decoding first and falls back to latin-1 (which can decode
any byte sequence) if the file contains non-UTF-8 bytes, so odd encodings
don't crash the whole submission.
"""

from pathlib import Path

from document_processors.base_parser import BaseDocumentParser, DocumentParsingError
from utils.logger import get_logger

logger = get_logger(__name__)


class TXTParser(BaseDocumentParser):
    """Parser for extracting plain text from .txt files."""

    supported_extension = ".txt"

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
                "Extracted %d characters from TXT '%s'",
                len(extracted_text),
                file_path.name,
            )
            return extracted_text

        except Exception as exc:  # noqa: BLE001 - convert any parsing failure to a domain error
            logger.error("Failed to read TXT '%s': %s", file_path.name, exc)
            raise DocumentParsingError(
                f"Could not extract text from TXT '{file_path.name}': {exc}"
            ) from exc
