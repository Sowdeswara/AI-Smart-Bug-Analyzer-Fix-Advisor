"""
base_parser.py

Defines the common interface that every document parser must implement.

Each supported file format (PDF, DOCX, TXT, LOG) has its own parser class
that inherits from BaseDocumentParser and implements `extract_text`. This
keeps parsing logic isolated per format and makes it straightforward to
add support for new formats later (e.g. CSV, JSON, HTML) without touching
any existing parser or the calling code.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class DocumentParsingError(Exception):
    """Raised when a document cannot be parsed or text cannot be extracted."""


class BaseDocumentParser(ABC):
    """
    Abstract base class for all document text parsers.

    Subclasses must implement `extract_text`, which takes a file path and
    returns the plain-text content of that file. No OCR, no formatting
    preservation, and no structural analysis — plain text extraction only,
    per the project scope for this phase.
    """

    #: File extension this parser supports, e.g. ".pdf". Must be overridden.
    supported_extension: str = ""

    @abstractmethod
    def extract_text(self, file_path: Path) -> str:
        """
        Extract plain text content from the given file.

        Args:
            file_path: Path to the file on disk.

        Returns:
            Extracted plain text as a string. May be an empty string if
            the document contains no extractable text.

        Raises:
            DocumentParsingError: If the file cannot be read or parsed.
        """
        raise NotImplementedError

    def validate_file_exists(self, file_path: Path) -> None:
        """Shared helper: ensure the file exists before attempting to parse it."""
        if not file_path.exists() or not file_path.is_file():
            raise DocumentParsingError(f"File not found: {file_path}")
