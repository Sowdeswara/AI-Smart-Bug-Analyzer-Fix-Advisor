"""
agent_orchestrator.py

Coordinates the execution of all analysis agents in sequence and assembles
the final AnalysisContext.

Design:
  - Agents are injected via constructor (list of BaseAgent instances).
  - The orchestrator is responsible ONLY for sequencing and merging.
  - No business logic lives here — each agent encapsulates its own.
  - Future agents (Root Cause, Duplicate Detection, Remediation) can be
    added to the agent list without modifying this module.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import List, Optional

from agents.base_agent import BaseAgent
from agents.triage_agent import TriageAgent
from agents.log_analysis_agent import LogAnalysisAgent
from agents.root_cause_agent import RootCauseAgent
from agents.duplicate_detection_agent import DuplicateDetectionAgent
from agents.remediation_agent import RemediationAgent
from models.agent_outputs import (
    AgentTiming,
    AnalysisMetadata,
    SubmissionData,
)
from models.analysis_context import AnalysisContext
from services.retrieval_service import retrieve_similar_bugs
from services.matching_service import calculate_matching_factors
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class AgentOrchestrator:
    """
    Coordinates agent execution and builds the AnalysisContext.

    Usage:
        orchestrator = AgentOrchestrator()
        context = orchestrator.analyze(submission_data)
    """

    def __init__(
        self,
        agents: Optional[List[BaseAgent]] = None,
    ) -> None:
        # Default agent lineup for Milestone 4 (Triage -> Log Analysis -> Duplicate Detection -> Root Cause -> Remediation)
        self._agents = agents or [
            TriageAgent(),
            LogAnalysisAgent(),
            DuplicateDetectionAgent(),
            RootCauseAgent(),
            RemediationAgent(),
        ]
        self._agent_map = {agent.name: agent for agent in self._agents}
        logger.info(
            "AgentOrchestrator initialized with agents: %s",
            [a.name for a in self._agents],
        )

    def initialize(self) -> None:
        """Initialize all agents (called once at startup)."""
        for agent in self._agents:
            agent.initialize()
            logger.info("Agent '%s' initialized.", agent.name)

    def analyze(
        self,
        submission: SubmissionData,
    ) -> AnalysisContext:
        """
        Run the full analysis pipeline.

        1. Build initial AnalysisContext with submission data
        2. Retrieve historical bugs via RAG
        3. Execute each agent in sequence
        4. Assemble metadata and return the complete context
        """
        total_start = time.perf_counter()
        agent_timings: List[AgentTiming] = []

        # --- Step 1: Build initial context ---
        context = AnalysisContext(submission=submission)
        logger.info("Orchestrator: Starting analysis for '%s'", submission.title)

        # --- Step 2: Historical bug retrieval (RAG) ---
        t_rag_start = time.perf_counter()
        retrieved_bugs, retrieval_meta = retrieve_similar_bugs(
            submission.processed_text or submission.combined_text
        )

        # Calculate matching factors for each retrieved bug
        for bug in retrieved_bugs:
            factors = calculate_matching_factors(
                submission.combined_text, bug
            )
            bug["matching_factors"] = factors

        context.historical_bugs = retrieved_bugs
        context.retrieval_metadata = retrieval_meta

        t_rag_elapsed = time.perf_counter() - t_rag_start
        agent_timings.append(AgentTiming(
            agent_name="retrieval",
            elapsed_seconds=round(t_rag_elapsed, 6),
            execution_time_ms=round(t_rag_elapsed * 1000, 2),
        ))
        logger.info(
            "Orchestrator: RAG retrieval completed in %.4f seconds (%d bugs).",
            t_rag_elapsed, len(retrieved_bugs),
        )

        # --- Step 3: Execute each agent ---
        for agent in self._agents:
            if agent.name == "log_analysis":
                st_content = context.submission.stack_trace if (context.submission and context.submission.stack_trace) else ""
                st_len = len(st_content)
                st_preview = (st_content[:200] + "...") if st_len > 200 else st_content
                logger.info(
                    "Orchestrator invoking '%s': stack_trace length=%d chars | preview=%r",
                    agent.name,
                    st_len,
                    st_preview,
                )

            try:
                output, elapsed = agent.run(context)
                
                # Write to the correct slot in context dynamically
                if hasattr(context, agent.name):
                    setattr(context, agent.name, output)
                else:
                    logger.warning("Context has no slot for agent '%s'. Output discarded.", agent.name)
            except Exception as e:
                logger.error("Agent '%s' failed with error: %s", agent.name, str(e), exc_info=True)
                # If an agent fails, we record the failure but continue the pipeline
                # The agent itself should provide a fallback, but if it crashes completely:
                elapsed = 0.0
                if hasattr(context, agent.name):
                    # We leave it None or a failed object depending on milestone.
                    # For now, we leave it as whatever it defaulted to.
                    pass

            agent_timings.append(AgentTiming(
                agent_name=agent.name,
                elapsed_seconds=round(elapsed, 6),
                execution_time_ms=round(elapsed * 1000, 2),
            ))

        # --- Step 4: Assemble metadata ---
        total_elapsed = time.perf_counter() - total_start
        context.metadata = AnalysisMetadata(
            analysis_version=getattr(settings, "ANALYSIS_VERSION", "2.0"),
            processing_time_ms=int(round(total_elapsed * 1000)),
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent_timings=agent_timings,
        )

        logger.info(
            "Orchestrator: Analysis complete in %d ms. Agents: %s",
            context.metadata.processing_time_ms,
            [(t.agent_name, f"{t.elapsed_seconds:.3f}s") for t in agent_timings],
        )

        return context
