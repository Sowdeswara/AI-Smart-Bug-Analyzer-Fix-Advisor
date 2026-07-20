"""
parser_factory.py

Maps file extensions to the appropriate document parser and exposes a
single `extract_text_from_file` function used by the API layer.

To add support for a new file format in the future:
    1. Create a new parser class in document_processors/ that extends
       BaseDocumentParser and implements extract_text.
    2. Add one entry to the `_PARSERS` dictionary below.

No other code needs to change.
"""

from pathlib import Path
from typing import Dict

from document_processors.base_parser import BaseDocumentParser, DocumentParsingError
from document_processors.docx_parser import DOCXParser
from document_processors.log_parser import LOGParser
from document_processors.pdf_parser import PDFParser
from document_processors.txt_parser import TXTParser
from utils.logger import get_logger

logger = get_logger(__name__)

# Registry mapping file extension -> parser instance.
# Extend this dictionary to support additional file formats.
_PARSERS: Dict[str, BaseDocumentParser] = {
    ".pdf": PDFParser(),
    ".docx": DOCXParser(),
    ".txt": TXTParser(),
    ".log": LOGParser(),
}


def get_parser_for_extension(extension: str) -> BaseDocumentParser:
    """
    Look up the parser instance registered for a given file extension.

    Args:
        extension: File extension including the leading dot, e.g. ".pdf".

    Returns:
        The BaseDocumentParser instance that handles this extension.

    Raises:
        DocumentParsingError: If no parser is registered for the extension.
    """
    extension = extension.lower()
    parser = _PARSERS.get(extension)

    if parser is None:
        raise DocumentParsingError(f"No parser registered for extension '{extension}'.")

    return parser


def extract_text_from_file(file_path: Path) -> str:
    """
    Extract plain text from a file, automatically selecting the correct
    parser based on the file's extension.

    Args:
        file_path: Path to the file on disk.

    Returns:
        Extracted plain text as a string.

    Raises:
        DocumentParsingError: If the extension is unsupported or extraction fails.
    """
    extension = file_path.suffix.lower()
    parser = get_parser_for_extension(extension)

    logger.debug("Using %s to extract text from '%s'", type(parser).__name__, file_path.name)
    return parser.extract_text(file_path)
