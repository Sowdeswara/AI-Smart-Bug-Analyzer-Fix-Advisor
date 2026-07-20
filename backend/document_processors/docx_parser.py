"""
docx_parser.py

Extracts plain text from .docx files using python-docx.

Extracts both regular paragraph text and text inside tables, since bug
reports and QA documents frequently use tables for reproduction steps or
environment details. No formatting, styles, or images are extracted.
"""

from pathlib import Path

from docx import Document

from document_processors.base_parser import BaseDocumentParser, DocumentParsingError
from utils.logger import get_logger

logger = get_logger(__name__)


class DOCXParser(BaseDocumentParser):
    """Parser for extracting plain text from .docx files."""

    supported_extension = ".docx"

    def extract_text(self, file_path: Path) -> str:
        self.validate_file_exists(file_path)

        try:
            document = Document(str(file_path))
            text_chunks = []

            # Regular paragraph text, in document order.
            for paragraph in document.paragraphs:
                if paragraph.text and paragraph.text.strip():
                    text_chunks.append(paragraph.text)

            # Table cell text, since bug reports often use tables.
            for table in document.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        text_chunks.append(row_text)

            extracted_text = "\n".join(text_chunks).strip()
            logger.info(
                "Extracted %d characters from DOCX '%s'",
                len(extracted_text),
                file_path.name,
            )
            return extracted_text

        except Exception as exc:  # noqa: BLE001 - convert any parsing failure to a domain error
            logger.error("Failed to parse DOCX '%s': %s", file_path.name, exc)
            raise DocumentParsingError(
                f"Could not extract text from DOCX '{file_path.name}': {exc}"
            ) from exc
