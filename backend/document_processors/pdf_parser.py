"""
pdf_parser.py

Extracts plain text from PDF files using PyMuPDF (imported as `fitz`).

No OCR is performed — only text that is already embedded/selectable in
the PDF is extracted, per project scope for this phase.
"""

from pathlib import Path

import fitz  # PyMuPDF

from document_processors.base_parser import BaseDocumentParser, DocumentParsingError
from utils.logger import get_logger

logger = get_logger(__name__)


class PDFParser(BaseDocumentParser):
    """Parser for extracting plain text from .pdf files."""

    supported_extension = ".pdf"

    def extract_text(self, file_path: Path) -> str:
        self.validate_file_exists(file_path)

        try:
            text_chunks = []
            with fitz.open(file_path) as pdf_document:
                for page_number, page in enumerate(pdf_document, start=1):
                    page_text = page.get_text("text")
                    if page_text:
                        text_chunks.append(page_text)
                    else:
                        logger.debug(
                            "No extractable text found on page %s of %s",
                            page_number,
                            file_path.name,
                        )

            extracted_text = "\n".join(text_chunks).strip()
            logger.info(
                "Extracted %d characters from PDF '%s'",
                len(extracted_text),
                file_path.name,
            )
            return extracted_text

        except Exception as exc:  # noqa: BLE001 - convert any parsing failure to a domain error
            logger.error("Failed to parse PDF '%s': %s", file_path.name, exc)
            raise DocumentParsingError(
                f"Could not extract text from PDF '{file_path.name}': {exc}"
            ) from exc
