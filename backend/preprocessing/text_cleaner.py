"""
text_cleaner.py

Reusable text preprocessing utilities used to clean and normalize bug
report content before it is combined into the final structured output.

This module intentionally performs simple, deterministic, rule-based
text cleaning only. No NLP models, embeddings, or ML-based cleaning are
used at this phase - that is reserved for future AI agent milestones.
"""

import html
import re
from typing import List, Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# --- Precompiled regex patterns for performance and readability ---

_HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
_URL_PATTERN = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
_MULTIPLE_SPACES_PATTERN = re.compile(r"[ \t]+")
_MULTIPLE_BLANK_LINES_PATTERN = re.compile(r"\n{3,}")
# Keeps letters, numbers, common punctuation used in bug reports and stack traces
# (., ,, :, ;, /, \, -, _, (, ), [, ], {, }, quotes, #, @, and whitespace).
_UNNECESSARY_SYMBOLS_PATTERN = re.compile(
    r"[^a-zA-Z0-9\s.,:;/\\\-_()\[\]{}'\"#@=+<>!?]"
)


def remove_html(text: str) -> str:
    """Strip HTML tags and unescape HTML entities (e.g. &amp; -> &)."""
    if not text:
        return ""
    without_tags = _HTML_TAG_PATTERN.sub(" ", text)
    return html.unescape(without_tags)


def remove_urls(text: str) -> str:
    """Remove http(s) and www URLs from text."""
    if not text:
        return ""
    return _URL_PATTERN.sub("", text)


def normalize_line_endings(text: str) -> str:
    """Normalize Windows (\\r\\n) and old Mac (\\r) line endings to Unix (\\n)."""
    if not text:
        return ""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def normalize_whitespace(text: str) -> str:
    """
    Collapse repeated spaces/tabs into a single space and collapse 3+
    consecutive blank lines down to a maximum of one blank line, while
    preserving intentional line breaks (important for stack traces).
    """
    if not text:
        return ""
    text = _MULTIPLE_SPACES_PATTERN.sub(" ", text)
    text = _MULTIPLE_BLANK_LINES_PATTERN.sub("\n\n", text)
    # Strip trailing whitespace on each line without collapsing the newlines themselves.
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def remove_unnecessary_symbols(text: str) -> str:
    """
    Remove symbols/characters not typically meaningful in bug reports or
    stack traces (e.g. stray control characters, emoji, decorative unicode),
    while preserving punctuation commonly found in code and file paths.
    """
    if not text:
        return ""
    return _UNNECESSARY_SYMBOLS_PATTERN.sub("", text)


def clean_stack_trace(stack_trace: Optional[str]) -> str:
    """
    Clean a stack trace string.

    Stack traces get lighter-touch cleaning than free-text descriptions:
    line breaks and indentation carry real meaning (call hierarchy), so
    whitespace collapsing is intentionally gentler here - only trailing
    whitespace and excessive blank lines are removed, HTML/URLs are still
    stripped in case the trace was copy-pasted from a browser console.
    """
    if not stack_trace:
        return ""

    cleaned = normalize_line_endings(stack_trace)
    cleaned = remove_html(cleaned)
    cleaned = remove_urls(cleaned)
    cleaned = _MULTIPLE_BLANK_LINES_PATTERN.sub("\n\n", cleaned)
    lines = [line.rstrip() for line in cleaned.split("\n")]
    return "\n".join(lines).strip()


def clean_text(text: Optional[str]) -> str:
    """
    Apply the full standard cleaning pipeline to a piece of free text:
    normalize line endings -> remove HTML -> remove URLs -> remove
    unnecessary symbols -> normalize whitespace.

    Used for bug titles, descriptions, and extracted document text.
    """
    if not text:
        return ""

    cleaned = normalize_line_endings(text)
    cleaned = remove_html(cleaned)
    cleaned = remove_urls(cleaned)
    cleaned = remove_unnecessary_symbols(cleaned)
    cleaned = normalize_whitespace(cleaned)
    return cleaned


def build_combined_text(
    bug_description: str,
    stack_trace: Optional[str] = None,
    document_texts: Optional[List[str]] = None,
) -> str:
    """
    Merge the bug description, stack trace, and extracted document text
    into a single raw combined_text string with clear section labels.

    This is the RAW merge (before final cleaning) - see build_processed_text
    for the fully cleaned version used for downstream AI processing.
    """
    sections = []

    if bug_description:
        sections.append(f"[BUG DESCRIPTION]\n{bug_description.strip()}")

    if stack_trace:
        sections.append(f"[STACK TRACE]\n{stack_trace.strip()}")

    if document_texts:
        for index, doc_text in enumerate(document_texts, start=1):
            if doc_text and doc_text.strip():
                sections.append(f"[DOCUMENT {index}]\n{doc_text.strip()}")

    combined = "\n\n".join(sections).strip()
    logger.debug("Built combined_text with %d section(s)", len(sections))
    return combined


def build_processed_text(combined_text: str) -> str:
    """
    Produce the final, fully cleaned version of the combined text, ready
    for future AI agent consumption (triage, RCA, etc. in later milestones).

    Applies the full cleaning pipeline to the already-merged combined_text.
    """
    processed = clean_text(combined_text)
    logger.debug("Built processed_text (%d characters)", len(processed))
    return processed
