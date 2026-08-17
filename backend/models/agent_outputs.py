"""
agent_outputs.py

Strongly-typed Pydantic models for every agent's input and output.

These models form the data contract between agents, the orchestrator,
and the API layer.  Each model is self-contained — agents import only
the types they need, and the orchestrator assembles them into the
AnalysisContext.

All Optional fields default to None so that partial results (e.g. when a
stack trace is missing) are still valid Pydantic objects.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# -----------------------------------------------------------------------
# Submission data  (input to agents)
# -----------------------------------------------------------------------

class SubmissionData(BaseModel):
    """Normalized representation of a user's bug submission."""

    submission_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    title: str
    description: str
    stack_trace: str = ""
    uploaded_files: List[Dict[str, Any]] = Field(default_factory=list)
    combined_text: str = ""
    processed_text: str = ""


# -----------------------------------------------------------------------
# Triage Agent output
# -----------------------------------------------------------------------

class TriageOutput(BaseModel):
    """Structured output of the Triage Agent."""

    severity: str = Field(
        ..., description="Critical | High | Medium | Low"
    )
    priority: str = Field(
        ..., description="P0 | P1 | P2 | P3 | P4"
    )
    affected_component: str = Field(
        default="Unknown",
        description="Best-guess component derived from keywords/stack trace.",
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0,
        description="Confidence score between 0.0 and 1.0.",
    )
    reasoning: str = Field(
        ..., description="Human-readable explanation of the triage decision.",
    )
    status: str = "Completed"
    decision_process: str = ""
    evidence_used: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


# -----------------------------------------------------------------------
# Log Analysis Agent output
# -----------------------------------------------------------------------

class LogAnalysisOutput(BaseModel):
    """Structured output of the Log Analysis Agent."""

    exception_type: str = "Not Available"
    error_message: str = "Not Available"
    failure_point: str = "Not Available"
    class_name: str = "Not Available"
    method_name: str = "Not Available"
    line_number: Optional[int] = None
    file_name: str = "Not Available"
    package: str = "Not Available"
    framework: str = "Not Available"
    language: str = "Not Available"
    code_path: List[str] = Field(default_factory=list)
    status: str = "Completed"
    decision_process: str = ""
    evidence_used: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


# -----------------------------------------------------------------------
# Root Cause Agent output (Milestone 3 - Phase 1)
# -----------------------------------------------------------------------

class RootCauseOutput(BaseModel):
    """Structured output of the Root Cause Agent."""

    root_cause_hypothesis: str = Field(
        ..., description="The most probable root cause hypothesis for the bug."
    )
    category: str = Field(
        default="Unknown",
        description="Defect category (e.g. Null Pointer Dereference, Database Failure).",
    )
    primary_indicator: str = Field(
        default="Unknown",
        description="Primary technical signal or failure point leading to the hypothesis.",
    )
    contributing_factors: List[str] = Field(
        default_factory=list,
        description="Secondary or environmental factors contributing to the defect.",
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0,
        description="Confidence score between 0.0 and 1.0.",
    )
    supporting_historical_evidence: List[str] = Field(
        default_factory=list,
        description="Corroborating resolutions or patterns from retrieved historical bugs.",
    )
    reasoning: str = Field(
        ..., description="Detailed causal reasoning and justification.",
    )
    decision_process: str = Field(
        default="",
        description="Step-by-step trace of how the root cause hypothesis was derived.",
    )
    evidence_used: List[str] = Field(
        default_factory=list,
        description="Extracted evidence items used during root cause analysis.",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Caveats, missing data notes, or confidence reduction warnings.",
    )
    status: str = "Completed"


# -----------------------------------------------------------------------
# Duplicate Detection Agent output (Milestone 3 - Phase 2)
# -----------------------------------------------------------------------

class MatchingFactors(BaseModel):
    """Multi-factor similarity breakdown for a duplicate candidate."""

    vector_similarity: float = Field(
        ..., ge=0.0, le=100.0,
        description="Semantic similarity score (0.0 to 100.0) from retrieval service.",
    )
    exception_match: bool = Field(
        default=False,
        description="Whether the exception type matches between submission and historical bug.",
    )
    component_match: bool = Field(
        default=False,
        description="Whether the affected component matches between submission and historical bug.",
    )
    failure_point_match: bool = Field(
        default=False,
        description="Whether the method, class, or stack frame overlaps with historical defect.",
    )
    keyword_overlap: float = Field(
        default=0.0, ge=0.0, le=100.0,
        description="Token keyword overlap score (0.0 to 100.0).",
    )
    composite_score: float = Field(
        ..., ge=0.0, le=100.0,
        description="Weighted multi-factor similarity score (0.0 to 100.0).",
    )


class DuplicateCandidate(BaseModel):
    """Structured representation of a single candidate duplicate defect."""

    bug_id: str = Field(..., description="Unique defect identifier (e.g. SHOP-102, ECLIPSE-108785).")
    project: str = Field(default="Unknown", description="Source repository or project name.")
    similarity: float = Field(..., ge=0.0, le=100.0, description="Composite similarity percentage (0-100%).")
    severity: str = Field(default="normal", description="Severity of the historical defect.")
    summary: str = Field(default="", description="Summary/title of the historical defect.")
    status: str = Field(default="CLOSED", description="Resolution or lifecycle status of the historical defect.")
    component: str = Field(default="Unknown", description="Component or subsystem of historical defect.")
    matching_reasons: List[str] = Field(default_factory=list, description="Specific alignment reasons (e.g. 'Same exception', 'Similar stack trace').")
    matching_factors: Optional[MatchingFactors] = Field(default=None, description="Detailed multi-factor breakdown.")


class DuplicateDetectionOutput(BaseModel):
    """Structured output of the Duplicate Detection Agent."""

    is_duplicate: bool = Field(
        ..., description="True if a confirmed duplicate defect is identified above threshold."
    )
    duplicate_confidence: float = Field(
        ..., ge=0.0, le=1.0,
        description="Confidence in duplicate classification between 0.0 and 1.0.",
    )
    primary_duplicate_id: Optional[str] = Field(
        default=None,
        description="Bug ID of the primary duplicate match, or None if unique.",
    )
    similarity_score: float = Field(
        default=0.0, ge=0.0, le=100.0,
        description="Similarity percentage of the top matching candidate.",
    )
    classification_verdict: str = Field(
        default="Unique Defect",
        description="High-level category: 'Confirmed Duplicate', 'Potential Duplicate', or 'Unique Defect'.",
    )
    verdict: str = Field(
        ..., description="Concise human-readable verdict (e.g., 'Duplicate Detected: Matches SHOP-102 (89%)')."
    )
    duplicate_candidates: List[DuplicateCandidate] = Field(
        default_factory=list,
        description="Top ranked duplicate defect candidates.",
    )
    matching_factors: Optional[MatchingFactors] = Field(
        default=None,
        description="Detailed multi-factor breakdown for the top candidate.",
    )
    reasoning: str = Field(
        ..., description="Detailed explanation of the duplicate determination."
    )
    decision_process: str = Field(
        default="",
        description="Step-by-step trace of how duplicate detection was performed.",
    )
    evidence_used: List[str] = Field(
        default_factory=list,
        description="Extracted evidence chips and matching indicators.",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Warnings or caveats (e.g., no historical matches available).",
    )
    status: str = "Completed"


class RemediationOutput(BaseModel):
    """
    Output generated by the Remediation Agent, detailing how to fix the identified bug.
    """
    remediation_strategy: str = Field(
        ..., description="High-level strategy category (e.g., 'Code Fix', 'Configuration Update', 'Architectural Change')."
    )
    proposed_fix: str = Field(
        ..., description="Recommended fix, which may include specific instructions, configuration changes, or safe illustrative code snippets."
    )
    verification_plan: str = Field(
        ..., description="Steps to verify the fix resolves the issue."
    )
    confidence_score: float = Field(
        default=0.0, ge=0.0, le=100.0,
        description="Deterministically calculated confidence in the proposed remediation (0-100%)."
    )
    affected_component: Optional[str] = Field(
        default=None, description="Component or subsystem being fixed."
    )
    target_location: Optional[str] = Field(
        default=None, description="Class, method, or file path when reliably identified."
    )
    prerequisites: Optional[str] = Field(
        default=None, description="Required configuration, migration, or dependencies."
    )
    potential_risks: Optional[str] = Field(
        default=None, description="Possible regressions or side effects of the proposed fix."
    )
    supporting_historical_evidence: List[str] = Field(
        default_factory=list, description="Relevant historical fixes from the existing RAG results."
    )
    decision_process: str = Field(
        default="", description="Step-by-step trace of how the remediation was determined."
    )
    evidence_used: List[str] = Field(
        default_factory=list, description="Measurable evidence supporting the remediation."
    )
    warnings: List[str] = Field(
        default_factory=list, description="Warnings, assumptions made, or missing context."
    )
    status: str = "Completed"


# -----------------------------------------------------------------------
# Analysis metadata
# -----------------------------------------------------------------------

class AgentTiming(BaseModel):
    """Execution timing for a single agent."""

    agent_name: str
    elapsed_seconds: float = 0.0
    execution_time_ms: float = 0.0
    execution_time_display: str = ""

    def model_post_init(self, __context: Any) -> None:
        if self.execution_time_ms == 0.0 and self.elapsed_seconds > 0:
            self.execution_time_ms = round(self.elapsed_seconds * 1000, 2)
        elif self.elapsed_seconds == 0.0 and self.execution_time_ms > 0:
            self.elapsed_seconds = round(self.execution_time_ms / 1000.0, 6)

        if not self.execution_time_display:
            ms = self.execution_time_ms
            if ms <= 0:
                self.execution_time_display = "< 0.1 ms"
            elif ms < 0.01:
                self.execution_time_display = "< 0.01 ms"
            elif ms < 1.0:
                self.execution_time_display = f"{ms:.2f} ms"
            elif ms < 1000:
                self.execution_time_display = f"{ms:.1f} ms"
            else:
                self.execution_time_display = f"{ms / 1000.0:.2f} s"


class AnalysisMetadata(BaseModel):
    """Metadata describing the analysis run."""

    analysis_version: str = "2.0"
    processing_time_ms: int = 0
    timestamp: str = ""
    agent_timings: List[AgentTiming] = Field(default_factory=list)
