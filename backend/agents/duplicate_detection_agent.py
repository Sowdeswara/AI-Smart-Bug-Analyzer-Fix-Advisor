"""
duplicate_detection_agent.py

Duplicate Detection Agent for Milestone 3 Phase 2.

Role & Invariants:
  - Evaluates bug submissions against historical defects retrieved from the
    Defect Knowledge Base.
  - Consumes existing AnalysisContext (historical_bugs, retrieval_metadata,
    submission, triage, log_analysis) without triggering secondary RAG
    retrievals or generating additional embeddings.
  - Built purely with Semantic Similarity + Deterministic Multi-Factor
    Heuristics (Zero LLM logic).
  - Storage-Agnostic: Consumes normalized similarity scores provided by the
    retrieval service rather than coupling to specific vector DB internals.
  - Generates strongly-typed DuplicateDetectionOutput with full explainability.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from agents.base_agent import BaseAgent
from models.agent_outputs import (
    DuplicateCandidate,
    DuplicateDetectionOutput,
    MatchingFactors,
)
from models.analysis_context import AnalysisContext
from utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Thresholds & Configuration
# ---------------------------------------------------------------------------
CONFIRMED_DUPLICATE_THRESHOLD = 80.0
CONFIRMED_VECTOR_ONLY_THRESHOLD = 88.0
POTENTIAL_DUPLICATE_THRESHOLD = 60.0
TOP_CANDIDATES_LIMIT = 3


class DuplicateDetectionAgent(BaseAgent):
    """
    Duplicate Detection Agent (Milestone 3 - Phase 2).

    Determines if an incoming bug submission is a duplicate or near-duplicate
    of known historical defects using multi-factor semantic similarity.
    """

    @property
    def name(self) -> str:
        return "duplicate_detection"

    def __init__(self) -> None:
        super().__init__()

    def initialize(self) -> None:
        """Initialize the Duplicate Detection Agent."""
        logger.info("DuplicateDetectionAgent initialized successfully (Semantic Heuristics Engine).")

    def analyze(self, context: AnalysisContext) -> DuplicateDetectionOutput:
        """
        Execute duplicate detection analysis on the provided AnalysisContext.
        """
        logger.info("Agent '%s' evaluating duplicate candidates...", self.name)

        submission = context.submission
        historical_bugs = context.historical_bugs or []
        triage = context.triage
        log_analysis = context.log_analysis

        # Track decision steps and evidence
        decision_steps: List[str] = []
        evidence: List[str] = []
        warnings: List[str] = []

        # 1. Check for empty historical bugs
        if not historical_bugs:
            logger.info("No historical bugs retrieved in context. Marking as unique.")
            decision_steps.append("1. Evaluated historical bug repository: 0 historical matches found.")
            decision_steps.append("2. Identified no candidate defects exceeding similarity baseline.")
            decision_steps.append("3. Classified submission as a unique, independent defect.")
            evidence.append("Historical Matches: 0")
            evidence.append("Verdict: Unique Defect")
            warnings.append("Defect knowledge base returned 0 historical matches; defect is classified as unique by default.")

            return DuplicateDetectionOutput(
                is_duplicate=False,
                duplicate_confidence=0.85,
                primary_duplicate_id=None,
                similarity_score=0.0,
                verdict="Unique Defect: No historical records available",
                duplicate_candidates=[],
                matching_factors=None,
                reasoning="No historical bug records were retrieved from the defect repository. The submission is treated as a unique defect.",
                decision_process="\n".join(decision_steps),
                evidence_used=evidence,
                warnings=warnings,
                status="Completed",
            )

        # 2. Extract submission signals for multi-factor comparison
        sub_title = (submission.title or "").strip()
        sub_desc = (submission.description or "").strip()
        sub_text = f"{sub_title} {sub_desc}".lower()
        sub_tokens = self._extract_tokens(sub_text)

        sub_exception = ""
        if log_analysis and log_analysis.exception_type and not log_analysis.exception_type.startswith("Not Available"):
            sub_exception = log_analysis.exception_type.strip()
        elif "exception" in sub_text or "error" in sub_text:
            sub_exception = self._extract_inline_exception(sub_text)

        sub_component = ""
        if triage and triage.affected_component and triage.affected_component != "Unknown":
            sub_component = triage.affected_component.strip()

        sub_failure_point = ""
        if log_analysis and log_analysis.failure_point and not log_analysis.failure_point.startswith("Not Available"):
            sub_failure_point = log_analysis.failure_point.strip()

        decision_steps.append(
            f"1. Ingested {len(historical_bugs)} historical defect match(es) from Defect Knowledge Base."
        )

        # Deduplicate historical bugs by bug_id, keeping the highest vector similarity
        unique_bugs: Dict[str, Dict[str, Any]] = {}
        for bug in historical_bugs:
            bug_id = str(bug.get("bug_id", "Unknown") or "Unknown")
            raw_sim = float(bug.get("similarity", 0.0))
            if bug_id not in unique_bugs:
                unique_bugs[bug_id] = bug
            else:
                existing_sim = float(unique_bugs[bug_id].get("similarity", 0.0))
                if raw_sim > existing_sim:
                    unique_bugs[bug_id] = bug

        deduped_bugs = list(unique_bugs.values())

        # 3. Evaluate each historical bug across multiple matching dimensions
        candidates: List[DuplicateCandidate] = []
        for bug in deduped_bugs:
            candidate = self._evaluate_candidate(
                bug=bug,
                sub_text=sub_text,
                sub_tokens=sub_tokens,
                sub_exception=sub_exception,
                sub_component=sub_component,
                sub_failure_point=sub_failure_point,
            )
            candidates.append(candidate)

        # Sort candidates descending by composite similarity score
        candidates.sort(key=lambda c: c.similarity, reverse=True)

        top_candidate = candidates[0]
        top_factors = top_candidate.matching_factors or MatchingFactors(
            vector_similarity=top_candidate.similarity,
            composite_score=top_candidate.similarity,
        )

        decision_steps.append(
            f"2. Evaluated multi-factor alignment for top candidate {top_candidate.project}/{top_candidate.bug_id} "
            f"(Vector: {top_factors.vector_similarity:.0f}%, Exception Match: {top_factors.exception_match}, "
            f"Component Match: {top_factors.component_match}, Method Overlap: {top_factors.failure_point_match})."
        )
        decision_steps.append(
            f"3. Derived composite multi-factor similarity score of {top_candidate.similarity:.1f}%."
        )

        # 4. Deterministic Classification & Threshold Evaluation
        is_duplicate = False
        duplicate_confidence = 0.50
        primary_duplicate_id: Optional[str] = None
        similarity_score = round(top_candidate.similarity, 1)
        verdict = ""
        reasoning = ""
        classification_verdict = "Unique Defect"

        # Explicit Classification Logic (Milestone 3 rules)
        # Vector Similarity >= 88.0
        if top_factors.vector_similarity >= CONFIRMED_VECTOR_ONLY_THRESHOLD:
            is_duplicate = True
            classification_verdict = "Confirmed Duplicate"
            primary_duplicate_id = top_candidate.bug_id
            duplicate_confidence = min(0.98, max(0.85, 0.75 + (top_candidate.similarity - 80.0) * 0.015))
            verdict = f"Duplicate Detected: Matches {top_candidate.project} / {top_candidate.bug_id} ({top_factors.vector_similarity:.0f}% vector similarity)"
            reasons_str = ", ".join(top_candidate.matching_reasons) if top_candidate.matching_reasons else "High semantic overlap"
            reasoning = f"Submission exhibits very high semantic alignment ({top_factors.vector_similarity:.1f}% vector similarity) with historical defect {top_candidate.project}/{top_candidate.bug_id}. Key matching indicators: {reasons_str}."
            decision_steps.append(f"4. Confirmed duplicate vector threshold exceeded (Vector: {top_factors.vector_similarity:.1f}% >= {CONFIRMED_VECTOR_ONLY_THRESHOLD}%).")
            evidence.append(f"Verdict: Confirmed Duplicate")
            evidence.append(f"Primary Match: {top_candidate.project}/{top_candidate.bug_id}")

        # Composite Score >= 80.0 AND at least one supporting factor
        elif top_candidate.similarity >= CONFIRMED_DUPLICATE_THRESHOLD and (top_factors.exception_match or top_factors.component_match or top_factors.failure_point_match):
            is_duplicate = True
            classification_verdict = "Confirmed Duplicate"
            primary_duplicate_id = top_candidate.bug_id
            duplicate_confidence = min(0.95, max(0.80, 0.75 + (top_candidate.similarity - 80.0) * 0.015))
            verdict = f"Duplicate Detected: Matches {top_candidate.project} / {top_candidate.bug_id} ({similarity_score:.0f}% composite similarity)"
            reasons_str = ", ".join(top_candidate.matching_reasons) if top_candidate.matching_reasons else "Strong multi-factor overlap"
            reasoning = f"Submission exhibits strong semantic and technical alignment ({similarity_score:.1f}% composite similarity) with historical defect {top_candidate.project}/{top_candidate.bug_id}. Key matching indicators: {reasons_str}."
            decision_steps.append(f"4. Confirmed duplicate threshold exceeded (Score: {similarity_score:.1f}% >= {CONFIRMED_DUPLICATE_THRESHOLD}% with supporting factors).")
            evidence.append(f"Verdict: Confirmed Duplicate")
            evidence.append(f"Primary Match: {top_candidate.project}/{top_candidate.bug_id}")

        # Composite Score >= 60.0
        elif top_candidate.similarity >= POTENTIAL_DUPLICATE_THRESHOLD:
            is_duplicate = False
            classification_verdict = "Potential Duplicate"
            primary_duplicate_id = top_candidate.bug_id
            duplicate_confidence = min(0.85, max(0.65, 0.55 + (top_candidate.similarity - 60.0) * 0.01))
            verdict = f"Potential Duplicate: Moderate overlap with {top_candidate.project} / {top_candidate.bug_id} ({similarity_score:.0f}% composite similarity)"
            reasons_str = ", ".join(top_candidate.matching_reasons) if top_candidate.matching_reasons else "Partial semantic overlap"
            reasoning = f"Submission shares notable semantic and contextual overlap ({similarity_score:.1f}% composite similarity) with historical defect {top_candidate.project}/{top_candidate.bug_id}. Warrants manual engineer verification."
            decision_steps.append(f"4. Potential duplicate threshold satisfied (Score: {similarity_score:.1f}% in [{POTENTIAL_DUPLICATE_THRESHOLD}%, {CONFIRMED_DUPLICATE_THRESHOLD}%)).")
            evidence.append(f"Verdict: Potential Duplicate")
            evidence.append(f"Top Candidate: {top_candidate.project}/{top_candidate.bug_id}")

        # Unique Defect (< 60.0)
        else:
            is_duplicate = False
            classification_verdict = "Unique Defect"
            primary_duplicate_id = None
            duplicate_confidence = min(0.95, max(0.70, 1.0 - (top_candidate.similarity / 150.0)))
            verdict = "Unique Defect: No historical duplicates found"
            reasoning = f"Top historical candidate {top_candidate.project}/{top_candidate.bug_id} achieved only {similarity_score:.1f}% composite similarity, remaining below the potential duplicate threshold ({POTENTIAL_DUPLICATE_THRESHOLD}%)."
            decision_steps.append(f"4. Maximum similarity ({similarity_score:.1f}%) is below duplicate threshold ({POTENTIAL_DUPLICATE_THRESHOLD}%). Classified as Unique Defect.")
            evidence.append("Verdict: Unique Defect")

        # 5. Populate Evidence Chips
        evidence.append(f"Top Similarity: {top_factors.vector_similarity:.0f}%")
        evidence.append(f"Composite Score: {similarity_score:.1f}%")
        if top_factors.exception_match:
            evidence.append(f"Exception Match: {sub_exception or 'Exact Match'}")
        if top_factors.component_match:
            evidence.append(f"Component Match: {sub_component or top_candidate.component}")
        if top_factors.failure_point_match:
            evidence.append("Failure Point Overlap")
        if top_factors.keyword_overlap > 35.0:
            evidence.append(f"Keyword Overlap: {top_factors.keyword_overlap:.0f}%")

        # 6. Warnings
        if not submission.stack_trace:
            warnings.append("No stack trace provided; duplicate detection relied on semantic text and component matching.")

        # Restrict UI candidates to Top 3
        display_candidates = candidates[:TOP_CANDIDATES_LIMIT]

        decision_steps.append(
            f"5. Ranked top {len(display_candidates)} duplicate candidate(s) for explainability dashboard."
        )

        return DuplicateDetectionOutput(
            is_duplicate=is_duplicate,
            duplicate_confidence=round(duplicate_confidence, 2),
            primary_duplicate_id=primary_duplicate_id,
            similarity_score=similarity_score,
            classification_verdict=classification_verdict,
            verdict=verdict,
            duplicate_candidates=display_candidates,
            matching_factors=top_factors,
            reasoning=reasoning,
            decision_process="\n".join(decision_steps),
            evidence_used=evidence,
            warnings=warnings,
            status="Completed",
        )

    # -----------------------------------------------------------------------
    # Helper Methods
    # -----------------------------------------------------------------------

    def _evaluate_candidate(
        self,
        bug: Dict[str, Any],
        sub_text: str,
        sub_tokens: Set[str],
        sub_exception: str,
        sub_component: str,
        sub_failure_point: str,
    ) -> DuplicateCandidate:
        """Evaluate multi-factor similarity for a single historical bug."""
        raw_similarity = float(bug.get("similarity", 0.0))
        if 0.0 < raw_similarity <= 1.0:
            raw_similarity = raw_similarity * 100.0
        hist_title = str(bug.get("summary", "") or "")
        hist_desc = str(bug.get("description", "") or "")
        hist_text = f"{hist_title} {hist_desc}".lower()
        hist_comp = str(bug.get("component", "") or bug.get("category", "") or "Unknown")
        bug_id = str(bug.get("bug_id", "Unknown") or "Unknown")
        project = str(bug.get("project", "Unknown") or "Unknown")
        severity = str(bug.get("severity", "normal") or "normal")
        status = str(bug.get("status", "CLOSED") or "CLOSED")

        reasons: List[str] = []

        # 1. Vector / Base Semantic Similarity
        vector_sim = max(0.0, min(100.0, raw_similarity))

        # 2. Exception Match
        exception_match = False
        sub_exc_short = sub_exception.split(".")[-1].lower() if sub_exception else ""
        hist_exc = str(bug.get("exception_type", "") or "").lower()
        hist_exc_short = hist_exc.split(".")[-1] if hist_exc else ""

        if sub_exception and sub_exception.lower() not in ["not available", "unknown", "none"]:
            exc_clean = sub_exc_short.replace("exception", "").replace("error", "").strip()
            if (
                (hist_exc and (sub_exc_short == hist_exc_short or sub_exc_short in hist_exc or hist_exc_short in sub_exc_short))
                or (sub_exc_short and sub_exc_short in hist_text)
                or (sub_exception.lower() in hist_text)
                or (len(exc_clean) >= 4 and exc_clean in hist_text)
            ):
                exception_match = True
                reasons.append(f"Exception Match: {sub_exc_short or sub_exception}")

        # 3. Component Match
        component_match = False
        if sub_component and sub_component.lower() not in ["unknown", "general"]:
            comp_clean = sub_component.lower()
            if hist_comp and hist_comp.lower() not in ["unknown", "general"]:
                if comp_clean in hist_comp.lower() or hist_comp.lower() in comp_clean:
                    component_match = True
                    reasons.append(f"Component Match: {hist_comp}")
            elif comp_clean in hist_text:
                component_match = True
                reasons.append(f"Component Mentioned: {sub_component}")

        # 4. Failure Point / Method Overlap
        failure_point_match = False
        hist_fp = str(bug.get("failure_point", "") or "").lower()
        hist_cls = str(bug.get("failing_class", "") or "").lower()
        hist_mth = str(bug.get("failing_method", "") or "").lower()

        if sub_failure_point and sub_failure_point.lower() not in ["not available", "unknown", "none"]:
            # Extract method name or class name (e.g. from 'com.shop.OrderService.processOrder(OrderService.java:88)')
            fp_match = re.search(r'([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)\(', sub_failure_point)
            if fp_match:
                cls_name = fp_match.group(1).lower()
                mth_name = fp_match.group(2).lower()
                if (
                    (hist_cls and (cls_name in hist_cls or hist_cls in cls_name))
                    or (hist_mth and (mth_name in hist_mth or hist_mth in mth_name))
                    or (cls_name in hist_text and len(cls_name) >= 4)
                    or (mth_name in hist_text and len(mth_name) >= 4)
                ):
                    failure_point_match = True
                    reasons.append(f"Method/Class Overlap: {fp_match.group(1)}.{fp_match.group(2)}")
            elif sub_failure_point.lower() in hist_text or (hist_fp and sub_failure_point.lower() in hist_fp):
                failure_point_match = True
                reasons.append("Exact Failure Point Overlap")

        # 5. Keyword Overlap (Jaccard token similarity)
        hist_tokens = self._extract_tokens(hist_text)
        keyword_overlap = 0.0
        if sub_tokens and hist_tokens:
            intersection = len(sub_tokens.intersection(hist_tokens))
            union = len(sub_tokens.union(hist_tokens))
            keyword_overlap = round((intersection / max(1, union)) * 100.0, 1)

        # 6. Composite Score Calculation
        composite = vector_sim * 0.85
        if exception_match:
            composite += 8.0
        if component_match:
            composite += 5.0
        if failure_point_match:
            composite += 8.0
        if keyword_overlap > 35.0:
            composite += 4.0

        # Bound composite score
        composite_score = round(max(vector_sim, min(100.0, composite)), 1) if (exception_match or component_match or failure_point_match) else round(max(0.0, min(100.0, composite)), 1)

        factors = MatchingFactors(
            vector_similarity=round(vector_sim, 1),
            exception_match=exception_match,
            component_match=component_match,
            failure_point_match=failure_point_match,
            keyword_overlap=keyword_overlap,
            composite_score=composite_score,
        )

        return DuplicateCandidate(
            bug_id=bug_id,
            project=project,
            similarity=composite_score,
            severity=severity,
            summary=hist_title,
            status=status,
            component=hist_comp,
            matching_reasons=reasons,
            matching_factors=factors,
        )

    def _extract_tokens(self, text: str) -> Set[str]:
        """Extract alphanumeric keywords longer than 3 characters."""
        words = re.findall(r'[a-zA-Z0-9_]{4,}', text.lower())
        stopwords = {
            "this", "that", "with", "from", "have", "were", "when", "then",
            "also", "some", "what", "which", "there", "their", "about", "could",
            "should", "would", "other", "after", "before", "during", "while",
            "error", "issue", "problem", "failed", "fails", "failing", "does",
        }
        return {w for w in words if w not in stopwords}

    def _extract_inline_exception(self, text: str) -> str:
        """Find common exception names mentioned in text."""
        exc_patterns = [
            r'([A-Za-z0-9_]+Exception)',
            r'([A-Za-z0-9_]+Error)',
            r'(segmentation fault)',
            r'(connection refused)',
            r'(timed? ?out)',
            r'(deadlock)',
        ]
        for pat in exc_patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        return ""

    def validate_output(self, output: Any) -> bool:
        """Validate that output conforms to the DuplicateDetectionOutput contract."""
        if not isinstance(output, DuplicateDetectionOutput):
            return False
        if not (0.0 <= output.similarity_score <= 100.0):
            return False
        if not (0.0 <= output.duplicate_confidence <= 1.0):
            return False
        if not output.status or output.status not in ("Completed", "Failed"):
            return False
        return True

