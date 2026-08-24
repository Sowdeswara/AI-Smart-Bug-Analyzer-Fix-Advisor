"""
schemas.py

Pydantic v2 models for the data ingestion pipeline (Milestone 1).

Defines two models that represent a bug report at different stages:

- ``UnifiedBugReport`` — the raw normalized record produced by dataset
  adapters.  Contains the original fields with no derived data.
- ``ProcessedBugReport`` — the output of the preprocessing stage.
  Contains the cleaned ``combined_text`` and a flat ``metadata`` dict
  ready for downstream chunking and embedding.
"""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class UnifiedBugReport(BaseModel):
    """
    Normalized representation of a single bug report, regardless of the
    original data source (Mozilla, Apache, Eclipse).

    Every dataset adapter maps its source-specific field names into this
    common shape so that downstream stages (preprocessing, chunking,
    embedding) can work with a single, predictable structure.
    """

    bug_id: str = Field(
        ...,
        description="Source-prefixed unique identifier, e.g. 'mozilla-123456'.",
    )
    source: str = Field(
        ...,
        description="Origin dataset: 'mozilla', 'apache', or 'eclipse'.",
    )
    product: str = Field(
        default="",
        description="Product name (e.g. 'Firefox', 'HTTP Server').",
    )
    component: str = Field(
        default="",
        description="Component within the product.",
    )
    title: str = Field(
        default="",
        description="Bug summary / short description.",
    )
    description: str = Field(
        default="",
        description="Full bug description (first comment or long_desc body).",
    )
    status: str = Field(
        default="",
        description="Bug status, e.g. RESOLVED, VERIFIED, CLOSED.",
    )
    resolution: str = Field(
        default="",
        description="Resolution type, e.g. FIXED, WONTFIX, DUPLICATE.",
    )
    severity: str = Field(
        default="",
        description="Severity level, e.g. critical, major, normal, minor.",
    )
    priority: str = Field(
        default="",
        description="Priority level, e.g. P1, P2, P3.",
    )
    created_at: Optional[str] = Field(
        default=None,
        description="Creation timestamp (ISO-8601 string or original format).",
    )
    updated_at: Optional[str] = Field(
        default=None,
        description="Last modification timestamp.",
    )
    platform: str = Field(
        default="",
        description="OS or hardware platform.",
    )
    raw_comments: List[str] = Field(
        default_factory=list,
        description="All comment bodies as a list of strings.",
    )


class ProcessedBugReport(BaseModel):
    """
    A bug report after the preprocessing stage: text fields have been
    merged into ``combined_text``, cleaned, and validated.

    This is the typed interface between the preprocessor and the
    downstream chunker / embedder stages.
    """

    bug_id: str = Field(
        ...,
        description="Source-prefixed unique identifier, e.g. 'mozilla-123456'.",
    )
    source: str = Field(
        ...,
        description="Origin dataset: 'mozilla', 'apache', or 'eclipse'.",
    )
    combined_text: str = Field(
        ...,
        description=(
            "Cleaned, merged text (title + description + comments) "
            "ready for chunking."
        ),
    )
    metadata: Dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Flat string-valued metadata dict for ChromaDB storage. "
            "Contains product, component, severity, priority, status, "
            "resolution, platform, and timestamps."
        ),
    )
