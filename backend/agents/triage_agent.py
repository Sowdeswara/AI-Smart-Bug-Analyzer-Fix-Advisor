"""
triage_agent.py

Production-ready Triage Agent that determines severity, priority,
affected component, confidence, and reasoning for a bug submission.

Uses the official project scales:
  Severity:
    S1 – Blocker        (Catastrophic technical impact)
    S2 – Critical       (Severe technical impact)
    S3 – Major          (Major technical impact)
    S4 – Minor          (Minor technical impact)
    S5 – Trivial / Low  (Negligible technical impact)

  Priority:
    P1 – Highest        (Critical business urgency)
    P2 – High           (High business urgency)
    P3 – Medium         (Standard business urgency)
    P4 – Low            (Low business urgency)
    P5 – Lowest         (Lowest business urgency)

Combines multiple weighted heuristic signals:
  1. Exception-type scoring     (NullPointer, OOME, Segfault, etc.)
  2. Crash-indicator detection  (crash, fatal, core dumped, SIGSEGV)
  3. Failure-behaviour analysis (hang, freeze, timeout, infinite loop)
  4. Historical consensus       (severity distribution of RAG results)
  5. Component-hint extraction  (from stack traces and description text)
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from agents.base_agent import BaseAgent
from models.agent_outputs import TriageOutput
from models.analysis_context import AnalysisContext


# -----------------------------------------------------------------------
# Official Scale Definitions
# -----------------------------------------------------------------------

SEVERITY_SCALE = {
    "S1": "S1 – Blocker",
    "S2": "S2 – Critical",
    "S3": "S3 – Major",
    "S4": "S4 – Minor",
    "S5": "S5 – Trivial / Low",
}

PRIORITY_SCALE = {
    "P1": "P1 – Highest",
    "P2": "P2 – High",
    "P3": "P3 – Medium",
    "P4": "P4 – Low",
    "P5": "P5 – Lowest",
}

TECHNICAL_IMPACT_DESCRIPTIONS = {
    "S1 – Blocker": "Catastrophic technical impact: total system or core flow blockage, data corruption, or severe security flaw",
    "S2 – Critical": "Severe technical impact: fatal runtime exception, memory exhaustion, or deadlock impacting execution",
    "S3 – Major": "Major technical impact: significant feature impairment, timeouts, or infinite loops without total crash",
    "S4 – Minor": "Minor technical impact: non-critical operational defect or configuration anomaly with minimal system impediment",
    "S5 – Trivial / Low": "Negligible technical impact: cosmetic defect, layout misalignment, or minor UI flaw",
}

BUSINESS_URGENCY_DESCRIPTIONS = {
    "P1 – Highest": "Critical business urgency: requires immediate emergency triage and resolution",
    "P2 – High": "High business urgency: essential fix required in the current release cycle",
    "P3 – Medium": "Standard business urgency: scheduled for standard maintenance queue",
    "P4 – Low": "Low business urgency: non-urgent fix scheduled for future iterations",
    "P5 – Lowest": "Lowest business urgency: deferred or backlog task with trivial operational impact",
}


# -----------------------------------------------------------------------
# Scoring tables
# -----------------------------------------------------------------------

# Exception keywords → (severity_points, label)
_EXCEPTION_SCORES: Dict[str, tuple[int, str]] = {
    "nullpointerexception":     (30, "NullPointerException"),
    "null reference":           (30, "Null reference"),
    "nullptr":                  (30, "Null pointer (C++)"),
    "outofmemoryerror":         (45, "OutOfMemoryError"),
    "oom":                      (40, "Out of memory"),
    "memoryerror":              (40, "MemoryError"),
    "bad_alloc":                (40, "std::bad_alloc"),
    "segmentation fault":       (50, "Segmentation fault"),
    "segfault":                 (50, "Segfault"),
    "sigsegv":                  (50, "SIGSEGV"),
    "sigabrt":                  (45, "SIGABRT"),
    "stackoverflowerror":       (35, "StackOverflowError"),
    "deadlock":                 (40, "Deadlock"),
    "classnotfoundexception":   (20, "ClassNotFoundException"),
    "connectionrefused":        (25, "Connection refused"),
    "timeoutexception":         (25, "TimeoutException"),
    "ssl":                      (20, "SSL / TLS error"),
    "arithmeticexception":      (15, "ArithmeticException"),
    "indexoutofboundsexception": (15, "IndexOutOfBoundsException"),
    "typeerror":                (20, "TypeError"),
    "valueerror":               (15, "ValueError"),
    "keyerror":                 (15, "KeyError"),
    "attributeerror":           (20, "AttributeError"),
    "importerror":              (15, "ImportError"),
    "filenotfounderror":        (15, "FileNotFoundError"),
    "permissionerror":          (20, "PermissionError"),
    "ioerror":                  (15, "IOError"),
}

# Crash indicators → points
_CRASH_INDICATORS: Dict[str, int] = {
    "crash":        20,
    "crashed":      20,
    "fatal":        25,
    "fatal error":  30,
    "core dumped":  30,
    "core dump":    30,
    "terminate called": 25,
    "abort":        20,
    "panic":        25,
    "bsod":         30,
    "unrecoverable": 25,
}

# Failure-behaviour keywords → points
_FAILURE_BEHAVIOURS: Dict[str, int] = {
    "hang":             15,
    "hangs":            15,
    "freeze":           15,
    "frozen":           15,
    "timeout":          15,
    "timed out":        15,
    "infinite loop":    20,
    "infinite redirect": 20,
    "not responding":   15,
    "unresponsive":     15,
    "deadlock":         20,
    "race condition":   15,
    "data loss":        25,
    "data corruption":  30,
    "security":         20,
    "vulnerability":    25,
    "injection":        25,
    "unauthorized":     20,
}

# Component-hint patterns (regex, component_name)
_COMPONENT_PATTERNS: List[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(auth|login|logout|token|jwt|session|oauth|credential)\b", re.I), "Authentication"),
    (re.compile(r"\b(memory|heap|gc|garbage collect|leak|allocation|oom|outofmemory)\b", re.I), "Memory Management"),
    (re.compile(r"\b(thread|concurrent|parallel|async|lock|mutex|semaphore|deadlock)\b", re.I), "Concurrency"),
    (re.compile(r"\b(database|db|sql|query|postgres|mysql|mongo|redis|connection pool|migration|record)\b", re.I), "Database"),
    (re.compile(r"\b(api|endpoint|rest|graphql|gateway)\b", re.I), "API / Backend"),
    (re.compile(r"\b(network|socket|tcp|udp|dns|ssl|tls|certificate|proxy)\b", re.I), "Networking"),
    (re.compile(r"\b(config|configuration|env var|environment variable|\.properties|\.env|\.yaml|\.yml)\b", re.I), "Configuration"),
    (re.compile(r"\b(file|disk|storage|upload|download|path|directory|filesystem)\b", re.I), "File System"),
    (re.compile(r"\b(ui|frontend|css|dom|render|layout|button|dialog|modal)\b", re.I), "UI / Frontend"),
    (re.compile(r"\b(test|unit test|integration test|ci|build|pipeline|deploy)\b", re.I), "Build / CI"),
    (re.compile(r"\b(log|logging|monitor|metric|observability)\b", re.I), "Logging / Monitoring"),
    (re.compile(r"\b(cache|caching|ttl|eviction)\b", re.I), "Caching"),
]


# -----------------------------------------------------------------------
# Severity / Priority mapping helpers
# -----------------------------------------------------------------------

def _score_to_severity(score: int, text: str = "") -> str:
    """Map heuristic score and technical impact signals to official Severity scale (S1-S5)."""
    # S1 - Blocker: Catastrophic data corruption, critical injection / vulnerability, or fatal core segfault
    if (
        "data corruption" in text
        or "data loss" in text
        or "injection" in text
        or "vulnerability" in text
        or "core dumped" in text
        or score >= 95
    ):
        return SEVERITY_SCALE["S1"]
    
    # S2 - Critical: Severe application crash, unhandled exceptions, deadlock, OOM
    if score >= 30:
        return SEVERITY_SCALE["S2"]
    
    # S3 - Major: Feature timeouts, infinite redirects/loops, degraded workflows
    if score >= 15:
        return SEVERITY_SCALE["S3"]
    
    # S4 - Minor: Low-impact defects, configuration issues, non-fatal anomalies
    if score >= 1 or "config" in text or "misspelled" in text:
        return SEVERITY_SCALE["S4"]
    
    # S5 - Trivial / Low: Cosmetic, minor UI/CSS issues
    return SEVERITY_SCALE["S5"]


def _severity_to_priority(severity: str, score: int = 0, text: str = "") -> str:
    """Map severity and business urgency to official Priority scale (P1-P5)."""
    if severity == SEVERITY_SCALE["S1"]:
        return PRIORITY_SCALE["P1"]
    
    if severity == SEVERITY_SCALE["S2"]:
        # Severe crashes or fatal exceptions demand immediate P1 urgency
        if score >= 45 or "crash" in text or "fatal" in text or "sigsegv" in text or "deadlock" in text:
            return PRIORITY_SCALE["P1"]
        return PRIORITY_SCALE["P2"]
    
    if severity == SEVERITY_SCALE["S3"]:
        return PRIORITY_SCALE["P3"]
    
    if severity == SEVERITY_SCALE["S4"]:
        return PRIORITY_SCALE["P4"]
    
    return PRIORITY_SCALE["P5"]


# -----------------------------------------------------------------------
# Triage Agent
# -----------------------------------------------------------------------

class TriageAgent(BaseAgent):
    """
    Weighted-heuristic triage agent.

    Combines exception keywords, crash indicators, failure behaviour,
    historical consensus, and component hints to produce a severity and priority
    assessment using official project scales (S1-S5 and P1-P5).
    """

    @property
    def name(self) -> str:
        return "triage"

    # ------------------------------------------------------------------
    # Core analysis
    # ------------------------------------------------------------------

    def analyze(self, context: AnalysisContext) -> TriageOutput:
        text = (
            f"{context.submission.title} "
            f"{context.submission.description} "
            f"{context.submission.stack_trace}"
        ).lower()

        score = 0
        reasons: List[str] = []

        # --- Signal 1: Exception keywords ---
        exception_score, exception_reasons = self._score_exceptions(text)
        score += exception_score
        reasons.extend(exception_reasons)

        # --- Signal 2: Crash indicators ---
        crash_score, crash_reasons = self._score_crash_indicators(text)
        score += crash_score
        reasons.extend(crash_reasons)

        # --- Signal 3: Failure behaviours ---
        behaviour_score, behaviour_reasons = self._score_failure_behaviours(text)
        score += behaviour_score
        reasons.extend(behaviour_reasons)

        # --- Signal 4: Historical consensus ---
        hist_score, hist_reasons = self._score_historical_consensus(
            context.historical_bugs
        )
        score += hist_score
        reasons.extend(hist_reasons)

        # --- Component detection ---
        component = self._detect_component(text)

        # --- Derive official Severity (S1-S5) and Priority (P1-P5) ---
        severity = _score_to_severity(score, text)
        priority = _severity_to_priority(severity, score, text)

        # Technical & business criteria descriptions
        tech_impact_desc = TECHNICAL_IMPACT_DESCRIPTIONS.get(severity, "Evaluated technical impact.")
        biz_urgency_desc = BUSINESS_URGENCY_DESCRIPTIONS.get(priority, "Evaluated business urgency.")

        # --- Confidence from signal diversity ---
        signal_count = sum([
            exception_score > 0,
            crash_score > 0,
            behaviour_score > 0,
            hist_score > 0,
        ])
        confidence = min(1.0, 0.4 + (signal_count * 0.15))

        # Boost confidence if historical bugs agree
        if hist_score > 0 and signal_count >= 2:
            confidence = min(1.0, confidence + 0.05)

        if not reasons:
            reasons.append(
                "No strong severity indicators detected. Defaulting to S5 – Trivial / Low baseline."
            )

        reasoning = (
            f"Severity determined as {severity} ({tech_impact_desc}) based on heuristic indicators: "
            f"{'; '.join(reasons)}. Priority assigned as {priority} ({biz_urgency_desc}). "
            f"Confidence={confidence:.2f} ({signal_count}/4 corroborating signals)."
        )
        
        # Historical consensus strings
        hist_severities = [bug.get("severity", "unknown") for bug in context.historical_bugs[:3]]
        if not hist_severities:
            hist_severities = ["none"]

        decision_process = (
            f"1. Evaluated technical impact indicators from submission (detected heuristic signals, score={score}).\n"
            f"2. Evaluated historical consensus across defect knowledge base ({', '.join(hist_severities)}).\n"
            f"3. Classified Severity as {severity} based on technical impact criteria: {tech_impact_desc}.\n"
            f"4. Assigned Priority as {priority} based on business urgency criteria: {biz_urgency_desc}.\n"
            f"5. Derived confidence score of {confidence:.2f} from {signal_count} corroborating signal(s)."
        )

        return TriageOutput(
            severity=severity,
            priority=priority,
            affected_component=component,
            confidence=round(confidence, 2),
            reasoning=reasoning,
            status="Completed",
            decision_process=decision_process,
            evidence_used=reasons,
            warnings=[] if score > 0 else ["No strong severity indicators detected."]
        )

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_output(self, output: Any) -> bool:
        if not isinstance(output, TriageOutput):
            return False
        valid_severities = [
            "S1 – Blocker", "S2 – Critical", "S3 – Major", "S4 – Minor", "S5 – Trivial / Low",
            "S1 - Blocker", "S2 - Critical", "S3 - Major", "S4 - Minor", "S5 - Trivial / Low",
            "Blocker", "Critical", "Major", "Minor", "Low"
        ]
        valid_priorities = [
            "P1 – Highest", "P2 – High", "P3 – Medium", "P4 – Low", "P5 – Lowest",
            "P1 - Highest", "P2 - High", "P3 - Medium", "P4 - Low", "P5 - Lowest",
            "P0", "P1", "P2", "P3", "P4", "P5"
        ]
        if not any(s in output.severity for s in ["S1", "S2", "S3", "S4", "S5", "Critical", "High", "Medium", "Low"]):
            return False
        if not any(p in output.priority for p in ["P1", "P2", "P3", "P4", "P5", "P0"]):
            return False
        if not (0.0 <= output.confidence <= 1.0):
            return False
        return True

    # ------------------------------------------------------------------
    # Private scoring helpers
    # ------------------------------------------------------------------

    def _score_exceptions(self, text: str) -> tuple[int, List[str]]:
        total = 0
        reasons: List[str] = []
        matched_labels = set()
        for keyword, (points, label) in _EXCEPTION_SCORES.items():
            pattern = rf"\b{re.escape(keyword)}\b" if len(keyword) <= 4 else re.escape(keyword)
            if re.search(pattern, text):
                if label not in matched_labels:
                    matched_labels.add(label)
                    total += points
                    reasons.append(f"Detected exception: {label} (+{points})")
        return total, reasons

    def _score_crash_indicators(self, text: str) -> tuple[int, List[str]]:
        total = 0
        reasons: List[str] = []
        # Sort by length descending so multi-word phrases match first
        matched_spans: List[tuple[int, int]] = []
        for keyword in sorted(_CRASH_INDICATORS.keys(), key=len, reverse=True):
            points = _CRASH_INDICATORS[keyword]
            pattern = rf"\b{re.escape(keyword)}\b"
            for match in re.finditer(pattern, text):
                start, end = match.span()
                # Check if overlapping with an already matched longer phrase
                if not any(s <= start and end <= e for s, e in matched_spans):
                    matched_spans.append((start, end))
                    total += points
                    reasons.append(f"Crash indicator: '{keyword}' (+{points})")
                    break
        return total, reasons

    def _score_failure_behaviours(self, text: str) -> tuple[int, List[str]]:
        total = 0
        reasons: List[str] = []
        matched_spans: List[tuple[int, int]] = []
        for keyword in sorted(_FAILURE_BEHAVIOURS.keys(), key=len, reverse=True):
            points = _FAILURE_BEHAVIOURS[keyword]
            pattern = rf"\b{re.escape(keyword)}\b"
            for match in re.finditer(pattern, text):
                start, end = match.span()
                if not any(s <= start and end <= e for s, e in matched_spans):
                    matched_spans.append((start, end))
                    total += points
                    reasons.append(f"Failure behaviour: '{keyword}' (+{points})")
                    break
        return total, reasons

    def _score_historical_consensus(
        self, historical_bugs: List[Dict[str, Any]]
    ) -> tuple[int, List[str]]:
        if not historical_bugs:
            return 0, []

        severity_weights = {
            "critical": 4, "blocker": 4,
            "major": 3, "high": 3,
            "normal": 2, "medium": 2,
            "minor": 1, "trivial": 1, "low": 1, "enhancement": 0,
        }

        weighted_sum = 0
        count = 0
        for bug in historical_bugs[:5]:
            sev = bug.get("severity", "").lower()
            w = severity_weights.get(sev, 2)
            sim = bug.get("similarity", 50) / 100.0
            weighted_sum += w * sim
            count += 1

        if count == 0:
            return 0, []

        avg = weighted_sum / count
        hist_score = int(avg * 5)

        top_severities = [
            bug.get("severity", "unknown") for bug in historical_bugs[:3]
        ]
        reason = (
            f"Historical consensus: top-3 severities={top_severities}, "
            f"weighted avg={avg:.2f} (+{hist_score})"
        )
        return hist_score, [reason]

    def _detect_component(self, text: str) -> str:
        for pattern, component in _COMPONENT_PATTERNS:
            if pattern.search(text):
                return component
        return "Unknown"
