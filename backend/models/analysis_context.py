"""
analysis_context.py

The single shared contract between all agents, the orchestrator, and the
persistence layer.

Design:
  - Milestone 2 populates `submission`, `triage`, `log_analysis`, `metadata`.
  - Milestone 3 fields (`root_cause`, `duplicate_detection`, `remediation`)
    are present as Optional[Any] = None so the schema is stable across
    milestones.
  - Agents read from and write to their designated slot only.
  - The complete AnalysisContext is serialized to JSON for persistence.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from models.agent_outputs import (
    AgentTiming,
    AnalysisMetadata,
    DuplicateDetectionOutput,
    LogAnalysisOutput,
    RootCauseOutput,
    SubmissionData,
    TriageOutput,
    RemediationOutput,
)


class AnalysisContext(BaseModel):
    """
    Central data object flowing through the agent pipeline.

    Each agent reads from existing fields and writes to exactly one slot.
    The orchestrator builds the initial context, sequences agents, and
    returns the final enriched context.
    """

    # --- Populated Agents ---
    submission: SubmissionData
    triage: Optional[TriageOutput] = None
    log_analysis: Optional[LogAnalysisOutput] = None
    duplicate_detection: Optional[DuplicateDetectionOutput] = None
    root_cause: Optional[RootCauseOutput] = None
    remediation: Optional[RemediationOutput] = None
    resolution_status: Optional[str] = None
    kb_metadata: Optional[Any] = None

    # --- Cross-cutting ---
    historical_bugs: List[Dict[str, Any]] = Field(default_factory=list)
    retrieval_metadata: Optional[Dict[str, Any]] = None
    metadata: AnalysisMetadata = Field(default_factory=AnalysisMetadata)

    @property
    def agent_timings(self) -> List[AgentTiming]:
        """Convenience accessor for agent timings stored in metadata."""
        return self.metadata.agent_timings
