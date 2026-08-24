"""
root_cause_agent.py

Production-ready Root Cause Agent that identifies the most probable cause
of a submitted bug by synthesizing:
  1. User submission data (title, description, stack trace)
  2. Triage Agent output (severity, priority, affected component, reasoning)
  3. Log Analysis Agent output (exception type, error message, failure point, code path, language)
  4. Retrieved historical bug matches (similarity, summaries, resolutions, matching factors)

Architectural Principles:
  - Grounded in RAG: Reuses existing historical bugs and retrieval metadata in
    AnalysisContext. Never triggers redundant retrieval or embedding generation.
  - Primary LLM Engine: The Gemini LLM is the primary reasoning engine for generating
    the root cause hypothesis when an API key is configured.
  - Deterministic Fallback: The deterministic rule-based engine is used only when
    the LLM is unavailable or an API call fails.
  - Transparent & Explainable: Generates a step-by-step decision process,
    corroborating historical evidence, contributing factors, and explicit confidence reasoning.
  - Safe & Immutable: Consumes only existing context without altering previous agent outputs.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from agents.base_agent import BaseAgent
from models.agent_outputs import LogAnalysisOutput, RootCauseOutput, TriageOutput
from models.analysis_context import AnalysisContext
from services.llm_service import (
    generate_completion,
    is_llm_configured,
    parse_json_response,
)

logger = logging.getLogger("ai_bug_analyzer.root_cause_agent")


# ---------------------------------------------------------------------------
# Causal Pattern Rules
# ---------------------------------------------------------------------------

_DEFECT_CATEGORIES = {
    "NULL_POINTER": "Null Pointer Dereference",
    "DATABASE": "Database / SQL Execution Failure",
    "MEMORY": "Memory Management & Resource Exhaustion",
    "CONCURRENCY": "Concurrency & Thread Synchronization",
    "NETWORK": "Network & I/O Communication Failure",
    "AUTH": "Authentication & Access Control",
    "CONFIG": "Configuration & Environment Anomaly",
    "FILESYSTEM": "File System & Storage Access",
    "UI": "UI & Frontend Rendering",
    "LOGIC": "Application Logic & State Inconsistency",
}


def _classify_category(
    exception_type: str,
    error_message: str,
    component: str,
    combined_text: str,
) -> Tuple[str, str, List[str]]:
    """
    Classify the primary defect category and extract contributing factors.
    Returns: (category, primary_indicator, contributing_factors)
    """
    text = f"{exception_type} {error_message} {component} {combined_text}".lower()
    factors: List[str] = []

    # 1. Null Pointer Dereference
    if any(k in text for k in ["nullpointerexception", "null reference", "nullptr", "none type", "attributeerror: 'nonetype'"]):
        category = _DEFECT_CATEGORIES["NULL_POINTER"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Null pointer dereference signal"
        factors.append("Attempted invocation or field access on an uninitialized/null object reference")
        if "param" in text or "argument" in text:
            factors.append("Missing defensive null parameter validation at method entry")
        if "return" in text:
            factors.append("Unexpected null return value from downstream dependency")
        return category, indicator, factors

    # 2. Database / SQL Execution Failure
    if any(k in text for k in ["sqlexception", "sqltimeout", "jdbc", "hibernate", "database", "communications link failure", "deadlock", "syntax error in sql", "psqlexception"]):
        category = _DEFECT_CATEGORIES["DATABASE"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Database transaction/connection failure"
        if "timeout" in text or "link failure" in text or "refused" in text:
            factors.append("Database server connection dropped, timed out, or connection pool exhausted")
        if "syntax" in text or "table" in text or "column" in text:
            factors.append("Malformed SQL query syntax or mismatched database schema migration")
        if "deadlock" in text or "lock" in text:
            factors.append("Database lock contention between concurrent transactions")
        if not factors:
            factors.append("Unhandled database driver exception during statement execution")
        return category, indicator, factors

    # 3. Memory & Resource Exhaustion
    if any(k in text for k in ["outofmemoryerror", "oom", "memoryerror", "bad_alloc", "heap", "memory leak", "gc overhead"]):
        category = _DEFECT_CATEGORIES["MEMORY"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Memory exhaustion / OutOfMemory"
        factors.append("Heap space exhaustion due to unconstrained object allocation or resource leak")
        factors.append("Garbage collection overhead limit exceeded during high volume processing")
        return category, indicator, factors

    # 4. Concurrency & Thread Synchronization
    if any(k in text for k in ["deadlock", "race condition", "thread", "concurrentmodificationexception", "interruptedexception", "lock starvation"]):
        category = _DEFECT_CATEGORIES["CONCURRENCY"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Thread synchronization contention"
        factors.append("Cyclic lock acquisition or unsynchronized shared mutable state across threads")
        factors.append("Non-atomic multi-step operation subjected to concurrent mutations")
        return category, indicator, factors

    # 5. Network & I/O Communication Failure
    if any(k in text for k in ["connectexception", "connection refused", "connectionrefused", "socket", "network", "ssl", "tls", "handshake", "timeoutexception", "sockettimeoutexception", "504 gateway", "502 bad gateway", "upstream server"]):
        category = _DEFECT_CATEGORIES["NETWORK"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Network connection / socket failure"
        factors.append("Remote host unreachable or TCP connection refused / timed out")
        factors.append("Network socket buffer exhaustion or latency spike under peak traffic")
        return category, indicator, factors

    # 6. Authentication & Access Control
    if any(k in text for k in ["unauthorized", "forbidden", "401", "403", "jwt", "token expired", "permissionerror", "accessdenied", "securityexception"]):
        category = _DEFECT_CATEGORIES["AUTH"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Authentication/Authorization failure"
        factors.append("Invalid, missing, or expired authentication credentials/token")
        factors.append("Insufficient role-based permissions to execute the requested operation")
        return category, indicator, factors

    # 7. Configuration & Environment Anomaly
    if any(k in text for k in ["classnotfoundexception", "noclassdeffounderror", "importerror", "modulenotfounderror", "config", "environment variable", "missing property"]):
        category = _DEFECT_CATEGORIES["CONFIG"]
        indicator = exception_type if "not available" not in exception_type.lower() else "Missing runtime dependency or configuration"
        factors.append("Missing required environment variables or configuration properties")
        factors.append("Classpath or dependency mismatch during runtime class loading")
        return category, indicator, factors

    # 8. File System & Storage Access
    if any(k in text for k in ["filenotfoundexception", "filenotfounderror", "ioexception", "permission denied", "no space left on device", "disk"]):
        category = _DEFECT_CATEGORIES["FILESYSTEM"]
        indicator = exception_type if "not available" not in exception_type.lower() else "File system I/O error"
        factors.append("Target file or directory path does not exist on the filesystem")
        factors.append("Insufficient file system permissions or disk space quota exceeded")
        return category, indicator, factors

    # 9. UI & Frontend Rendering
    if any(k in text for k in ["render", "dom", "layout", "misaligned", "css", "button", "dialog", "modal", "frontend"]):
        category = _DEFECT_CATEGORIES["UI"]
        indicator = "UI / Presentation Anomaly"
        factors.append("CSS styling conflict or invalid DOM state during component re-rendering")
        return category, indicator, factors

    # 10. Logic & General Defect
    category = _DEFECT_CATEGORIES["LOGIC"]
    indicator = exception_type if "not available" not in exception_type.lower() else (component if component != "Unknown" else "Application Logic Inconsistency")
    factors.append("Unexpected state transition or unhandled edge case in business logic")
    return category, indicator, factors


def _build_actionable_hypothesis(
    category: str,
    exception_type: str,
    failure_point: str,
    component: str,
    primary_indicator: str,
) -> str:
    """
    Construct a concise, technical, and actionable hypothesis referencing
    the isolated exception and failure point without generic hedging.
    """
    has_fp = bool(failure_point and not failure_point.startswith("Not Available"))
    has_exc = bool(exception_type and not exception_type.startswith("Not Available"))

    if has_fp and has_exc:
        if category == _DEFECT_CATEGORIES["NULL_POINTER"]:
            return f"{exception_type} at `{failure_point}`: dereference of an uninitialized or null object reference."
        if category == _DEFECT_CATEGORIES["DATABASE"]:
            return f"{exception_type} at `{failure_point}`: database query timeout or connection pool exhaustion."
        if category == _DEFECT_CATEGORIES["MEMORY"]:
            return f"{exception_type} at `{failure_point}`: JVM heap memory exhaustion during batch or object allocation."
        if category == _DEFECT_CATEGORIES["CONCURRENCY"]:
            return f"{exception_type} at `{failure_point}`: race condition or unsynchronized shared mutable state."
        if category == _DEFECT_CATEGORIES["AUTH"]:
            return f"{exception_type} at `{failure_point}`: authentication token validation failure or expired credentials."
        if category == _DEFECT_CATEGORIES["NETWORK"]:
            return f"{exception_type} at `{failure_point}`: network socket timeout or remote endpoint unreachable."
        if category == _DEFECT_CATEGORIES["CONFIG"]:
            return f"{exception_type} at `{failure_point}`: missing runtime class definition or unconfigured property."
        if category == _DEFECT_CATEGORIES["FILESYSTEM"]:
            return f"{exception_type} at `{failure_point}`: filesystem I/O failure or target path inaccessible."
        return f"{exception_type} at `{failure_point}`: unhandled runtime defect during execution."

    if has_fp:
        return f"{category} at `{failure_point}`: runtime failure triggered during method execution."

    if has_exc:
        comp_str = f" in {component}" if component and component != "Unknown" else ""
        return f"{category}: {exception_type} triggered{comp_str}."

    comp_str = component if component and component != "Unknown" else "application"
    return f"{category}: state or presentation anomaly detected in {comp_str}."


def _extract_historical_resolutions(historical_bugs: List[Dict[str, Any]]) -> List[str]:
    """Extract and format corroborating resolution patterns from top 2-3 retrieved historical bugs."""
    evidence_list: List[str] = []
    for bug in historical_bugs[:3]:
        bug_id = bug.get("id") or bug.get("bug_id") or "KB-Defect"
        sim = bug.get("similarity", 0)
        resolution = bug.get("resolution") or bug.get("status") or ""
        summary = bug.get("summary") or bug.get("title") or ""
        comp = bug.get("component") or "General"

        if resolution and resolution.lower() not in ["none", "unknown"]:
            evidence_list.append(f"Historical Match #{bug_id} ({sim}% similarity, {comp}): {resolution}")
        elif summary:
            evidence_list.append(f"Historical Match #{bug_id} ({sim}% similarity, {comp}): {summary[:80]}")

    return evidence_list


def _compute_confidence(
    category: str,
    log_output: Optional[LogAnalysisOutput],
    triage_output: Optional[TriageOutput],
    historical_bugs: List[Dict[str, Any]],
    has_stack_trace: bool,
) -> Tuple[float, List[str]]:
    """
    Compute a transparent, explainable confidence score.
    Returns: (confidence_score, explanation_steps)
    """
    base_confidence = 0.50
    confidence = base_confidence
    steps: List[str] = [f"Base confidence initialized to {base_confidence:.2f}."]

    # 1. Exception specificity
    if log_output and log_output.exception_type and not log_output.exception_type.startswith("Not Available"):
        confidence += 0.15
        steps.append(f"+0.15 for isolated specific exception ({log_output.exception_type}).")
    elif has_stack_trace:
        confidence += 0.05
        steps.append("+0.05 for parsed stack trace content.")

    # 2. Failure point precision
    if log_output and log_output.failure_point and not log_output.failure_point.startswith("Not Available"):
        confidence += 0.10
        steps.append(f"+0.10 for identified failure point ({log_output.failure_point}).")

    # 3. Historical consensus and similarity
    if historical_bugs:
        top_sim = historical_bugs[0].get("similarity", 0)
        if top_sim >= 75:
            confidence += 0.15
            steps.append(f"+0.15 for high historical RAG similarity ({top_sim}% on top match).")
        elif top_sim >= 50:
            confidence += 0.08
            steps.append(f"+0.08 for moderate historical RAG similarity ({top_sim}% on top match).")
        else:
            confidence += 0.03
            steps.append(f"+0.03 for retrieved historical defect matches ({top_sim}% similarity).")
    else:
        confidence -= 0.10
        steps.append("-0.10 due to absence of corroborating historical defect matches.")

    # 4. Component agreement
    if triage_output and triage_output.affected_component and triage_output.affected_component != "Unknown":
        confidence += 0.05
        steps.append(f"+0.05 for identified component domain ({triage_output.affected_component}).")

    # Bound strictly between 0.15 and 0.95
    confidence = max(0.15, min(0.95, confidence))
    return round(confidence, 2), steps


# ---------------------------------------------------------------------------
# Root Cause Agent
# ---------------------------------------------------------------------------

class RootCauseAgent(BaseAgent):
    """
    Production-ready Root Cause Agent.

    Synthesizes the user's submission, triage results, log analysis outputs,
    and historical RAG knowledge to identify the most probable root cause hypothesis.
    """

    @property
    def name(self) -> str:
        return "root_cause"

    def analyze(self, context: AnalysisContext) -> RootCauseOutput:
        """
        Execute root cause analysis on the provided AnalysisContext.
        Grounds reasoning strictly on context without re-querying RAG.
        """
        submission = context.submission
        triage = context.triage
        log_analysis = context.log_analysis
        historical_bugs = context.historical_bugs or []

        has_stack_trace = bool(
            (submission.stack_trace and submission.stack_trace.strip())
            or (log_analysis and log_analysis.failure_point and not log_analysis.failure_point.startswith("Not Available"))
        )

        exception_type = log_analysis.exception_type if log_analysis else "Not Available"
        error_message = log_analysis.error_message if log_analysis else "Not Available"
        failure_point = log_analysis.failure_point if log_analysis else "Not Available"
        component = triage.affected_component if triage else "Unknown"
        combined_text = submission.combined_text or f"{submission.title} {submission.description}"

        # 1. Classify Category and Indicators (Deterministic Authority)
        category, primary_indicator, contributing_factors = _classify_category(
            exception_type=exception_type,
            error_message=error_message,
            component=component,
            combined_text=combined_text,
        )

        # 2. Extract Supporting Historical Evidence (Top 2-3)
        historical_evidence = _extract_historical_resolutions(historical_bugs)

        # 3. Calculate Explainable Confidence Score (Deterministic Authority)
        confidence, confidence_steps = _compute_confidence(
            category=category,
            log_output=log_analysis,
            triage_output=triage,
            historical_bugs=historical_bugs,
            has_stack_trace=has_stack_trace,
        )

        # 4. Attempt LLM Reasoning if configured (enhances explanation, preserves category/confidence)
        if is_llm_configured():
            llm_output = self._reason_with_llm(
                context=context,
                category=category,
                primary_indicator=primary_indicator,
                contributing_factors=contributing_factors,
                historical_evidence=historical_evidence,
                confidence=confidence,
                confidence_steps=confidence_steps,
            )
            if llm_output:
                self._logger.info("Root Cause Agent successfully generated hypothesis via LLM reasoning.")
                return llm_output
            self._logger.info("LLM reasoning returned None or invalid response; falling back to deterministic causal engine.")

        # 5. Deterministic Causal Synthesis Engine (Rule-based Fallback)
        return self._generate_deterministic_output(
            context=context,
            category=category,
            primary_indicator=primary_indicator,
            contributing_factors=contributing_factors,
            historical_evidence=historical_evidence,
            confidence=confidence,
            confidence_steps=confidence_steps,
            has_stack_trace=has_stack_trace,
        )

    # -----------------------------------------------------------------------
    # Deterministic Reasoning Generator
    # -----------------------------------------------------------------------

    def _generate_deterministic_output(
        self,
        context: AnalysisContext,
        category: str,
        primary_indicator: str,
        contributing_factors: List[str],
        historical_evidence: List[str],
        confidence: float,
        confidence_steps: List[str],
        has_stack_trace: bool,
    ) -> RootCauseOutput:
        """Generate a production-ready deterministic root cause hypothesis."""
        log_analysis = context.log_analysis
        triage = context.triage
        submission = context.submission

        exception_type = log_analysis.exception_type if log_analysis else "Not Available"
        failure_point = log_analysis.failure_point if log_analysis else "Not Available"
        component = triage.affected_component if triage else "Unknown"

        # Build concise, technical, actionable hypothesis
        hypothesis = _build_actionable_hypothesis(
            category=category,
            exception_type=exception_type,
            failure_point=failure_point,
            component=component,
            primary_indicator=primary_indicator,
        )

        # Detailed causal reasoning
        reasoning_parts = [
            f"The primary root cause is classified as {category}.",
            f"Key technical indicator: {primary_indicator}.",
        ]
        if contributing_factors:
            reasoning_parts.append(f"Contributing factors include: {'; '.join(contributing_factors)}.")
        if historical_evidence:
            reasoning_parts.append(f"Corroborated by {len(historical_evidence)} historical defect pattern(s) from knowledge base.")
        else:
            reasoning_parts.append("Hypothesis formed from primary failure indicators and heuristic pattern synthesis.")

        reasoning = " ".join(reasoning_parts)

        # Decision Process Trace
        decision_steps = [
            f"1. Synthesized defect signals from submission title, description, and logs.",
            f"2. Evaluated runtime failure point: {failure_point if failure_point != 'Not Available' else 'No stack trace provided'}.",
            f"3. Grounded hypothesis in RAG defect repository ({len(context.historical_bugs[:3])} relevant defect match(es) evaluated).",
            f"4. Classified primary defect category as '{category}' with indicator '{primary_indicator}'.",
            f"5. Derived transparent confidence score of {confidence:.2f} based on: {' '.join(confidence_steps)}",
        ]

        # Evidence Used Chips
        evidence_used: List[str] = [f"Category: {category}"]
        if primary_indicator != "Unknown" and not primary_indicator.startswith("Not Available"):
            evidence_used.append(f"Indicator: {primary_indicator}")
        if triage and triage.affected_component != "Unknown":
            evidence_used.append(f"Component: {triage.affected_component}")
        if log_analysis and not log_analysis.failure_point.startswith("Not Available"):
            evidence_used.append(f"Failure Point: {log_analysis.failure_point}")
        if context.historical_bugs:
            top_sim = context.historical_bugs[0].get("similarity", 0)
            evidence_used.append(f"Historical Match: {top_sim}% similarity")

        # Warnings
        warnings: List[str] = []
        if not has_stack_trace:
            warnings.append("No stack trace or log content supplied; hypothesis inferred from descriptive text and defect knowledge base.")
        if not context.historical_bugs:
            warnings.append("No similar historical bugs found in knowledge base; relying on heuristic defect synthesis.")

        return RootCauseOutput(
            root_cause_hypothesis=hypothesis,
            category=category,
            primary_indicator=primary_indicator,
            contributing_factors=contributing_factors,
            confidence=confidence,
            supporting_historical_evidence=historical_evidence,
            reasoning=reasoning,
            decision_process="\n".join(decision_steps),
            evidence_used=evidence_used,
            warnings=warnings,
            status="Completed",
        )

    # -----------------------------------------------------------------------
    # LLM Reasoning Engine
    # -----------------------------------------------------------------------

    def _reason_with_llm(
        self,
        context: AnalysisContext,
        category: str,
        primary_indicator: str,
        contributing_factors: List[str],
        historical_evidence: List[str],
        confidence: float,
        confidence_steps: List[str],
    ) -> Optional[RootCauseOutput]:
        """
        Invoke configured LLM provider to enrich explanation, reasoning, and contributing factors.
        Category, primary indicator, and confidence score remain strictly authoritative.
        """
        submission = context.submission
        triage = context.triage
        log_analysis = context.log_analysis

        system_prompt = (
            "You are an expert root cause analysis agent for software defects. "
            "You are provided with a submitted bug, deterministic triage classification, log analysis results, "
            "and retrieved similar historical bugs from a knowledge base. "
            "The defect category, primary indicator, and confidence score are deterministically calculated by the rule engine and must remain authoritative. "
            "Your task is to provide a concise, technical, and actionable root_cause_hypothesis, in-depth technical reasoning, detailed step-by-step decision process, and specific contributing factors grounded in the provided logs and RAG results. "
            "Avoid vague speculation or generic hedging. Reference the exact exception and failure point when available. "
            "Respond strictly in valid JSON format."
        )

        hist_summary_str = ""
        for i, bug in enumerate(context.historical_bugs[:3], start=1):
            hist_summary_str += (
                f"\nHistorical Bug #{i}: ID={bug.get('id')}, Similarity={bug.get('similarity')}%, "
                f"Component={bug.get('component')}, Summary='{bug.get('summary')}', Resolution='{bug.get('resolution')}'"
            )

        prompt = f"""
Authoritative Deterministic Grounding:
- Deterministic Category: {category} (Authoritative - do not modify)
- Primary Indicator: {primary_indicator} (Authoritative - do not modify)
- Calculated Confidence Score: {confidence:.2f} (Authoritative - do not modify)
- Confidence Explanation: {' '.join(confidence_steps)}

Bug Submission:
- Title: {submission.title}
- Description: {submission.description}
- Stack Trace: {submission.stack_trace if submission.stack_trace else 'None provided'}

Triage Output:
- Severity: {triage.severity if triage else 'Unknown'}
- Priority: {triage.priority if triage else 'Unknown'}
- Component: {triage.affected_component if triage else 'Unknown'}
- Reasoning: {triage.reasoning if triage else 'N/A'}

Log Analysis Output:
- Language: {log_analysis.language if log_analysis else 'Not Available'}
- Exception: {log_analysis.exception_type if log_analysis else 'Not Available'}
- Error Message: {log_analysis.error_message if log_analysis else 'Not Available'}
- Failure Point: {log_analysis.failure_point if log_analysis else 'Not Available'}
- Framework: {log_analysis.framework if log_analysis else 'Not Available'}

Retrieved Historical Knowledge Base Matches (Top {len(context.historical_bugs[:3])}):{hist_summary_str if hist_summary_str else ' None found.'}

Please output a JSON object with the following fields:
{{
  "root_cause_hypothesis": "<concise, technical, and actionable 1-2 sentence hypothesis referencing exception and failure point>",
  "contributing_factors": ["<specific factor 1>", "<specific factor 2>"],
  "supporting_historical_evidence": ["<historical resolution/match 1>", "<historical resolution/match 2>"],
  "reasoning": "<in-depth technical explanation grounded in the provided logs and RAG results>",
  "decision_process": "<numbered step-by-step analysis trace detailing failure points and corroboration>",
  "evidence_used": ["<evidence chip 1>", "<evidence chip 2>"]
}}
"""

        try:
            raw_response = generate_completion(prompt=prompt, system_prompt=system_prompt, temperature=0.2)
            if not raw_response:
                return None

            data = parse_json_response(raw_response)
            if not data or "root_cause_hypothesis" not in data:
                return None

            hypothesis = str(data.get("root_cause_hypothesis", "")).strip()
            if not hypothesis:
                return None

            warnings: List[str] = []
            if not submission.stack_trace or not submission.stack_trace.strip():
                warnings.append("No executable stack trace supplied; hypothesis inferred from descriptive text and defect knowledge base.")
            if not context.historical_bugs:
                warnings.append("No similar historical defects found in knowledge base; relying on first-principles analysis.")

            return RootCauseOutput(
                root_cause_hypothesis=hypothesis,
                category=category,  # Strictly authoritative
                primary_indicator=primary_indicator,  # Strictly authoritative
                contributing_factors=list(data.get("contributing_factors", contributing_factors)),
                confidence=confidence,  # Strictly authoritative
                supporting_historical_evidence=list(data.get("supporting_historical_evidence", historical_evidence)),
                reasoning=str(data.get("reasoning", "")).strip(),
                decision_process=str(data.get("decision_process", "")).strip(),
                evidence_used=list(data.get("evidence_used", [f"Category: {category}"])),
                warnings=warnings,
                status="Completed",
            )
        except Exception as e:
            logger.warning("Error processing LLM response in RootCauseAgent: %s", e)
            return None

    # -----------------------------------------------------------------------
    # Validation
    # -----------------------------------------------------------------------

    def validate_output(self, output: Any) -> bool:
        """Validate that the output conforms to the RootCauseOutput contract."""
        if not isinstance(output, RootCauseOutput):
            return False
        if not output.root_cause_hypothesis or not output.root_cause_hypothesis.strip():
            return False
        if not (0.0 <= output.confidence <= 1.0):
            return False
        return True
