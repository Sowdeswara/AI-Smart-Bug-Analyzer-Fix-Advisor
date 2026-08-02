"""
base_agent.py

Abstract base class that every AI agent in the system must inherit from.

Defines a stable interface (initialize, analyze, validate_output) so that
all agents — current and future — are interchangeable from the orchestrator's
perspective.  The `run()` template method adds automatic timing and logging
around the concrete `analyze()` implementation.

Design decisions:
  - `analyze()` receives and returns an `AnalysisContext`.  Each agent reads
    the fields it needs and writes ONLY to its own designated slot.
  - `validate_output()` is called automatically by `run()` after `analyze()`.
  - Agents are stateless between calls; any persistent resources (models,
    DB connections) are initialized once in `initialize()`.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

from utils.logger import get_logger


class BaseAgent(ABC):
    """Abstract base class for all analysis agents."""

    def __init__(self) -> None:
        self._logger = get_logger(f"agents.{self.name}")

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent name (e.g. 'triage', 'log_analysis')."""
        ...

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """
        Optional one-time setup hook (load models, warm caches, etc.).

        Called by the orchestrator at application startup.  The default
        implementation is a no-op; override when the agent has expensive
        resources to pre-load.
        """

    @abstractmethod
    def analyze(self, context: Any) -> Any:
        """
        Execute the agent's core analysis logic.

        Args:
            context: An AnalysisContext instance.  The agent reads from
                existing fields and returns its typed output.

        Returns:
            The agent's typed output (e.g. TriageOutput, LogAnalysisOutput).
        """
        ...

    @abstractmethod
    def validate_output(self, output: Any) -> bool:
        """
        Validate the agent's output for structural correctness.

        Args:
            output: The value returned by `analyze()`.

        Returns:
            True if the output is valid and complete.
        """
        ...

    # ------------------------------------------------------------------
    # Template method
    # ------------------------------------------------------------------

    def run(self, context: Any) -> tuple[Any, float]:
        """
        Template method that wraps `analyze()` with timing and validation.

        Returns:
            Tuple of (agent_output, elapsed_seconds).
        """
        self._logger.info("Agent '%s' starting analysis...", self.name)
        start = time.perf_counter()

        output = self.analyze(context)

        elapsed = time.perf_counter() - start
        self._logger.info(
            "Agent '%s' completed in %.3f seconds.", self.name, elapsed
        )

        if not self.validate_output(output):
            self._logger.warning(
                "Agent '%s' output failed validation.", self.name
            )

        return output, elapsed
