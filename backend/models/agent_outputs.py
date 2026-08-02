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
