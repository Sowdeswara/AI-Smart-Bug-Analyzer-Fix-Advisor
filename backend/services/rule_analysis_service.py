from typing import Any, Dict, List


def generate_rule_based_analysis(
    user_text: str, historical_bugs: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Generate a mock analysis based on retrieved historical bugs.
    This serves as a placeholder until the LLM is integrated in Milestone 2.
    """
    if not historical_bugs:
        return {
            "severity": "Medium",
            "category": "Unknown Issue",
            "root_cause": "Insufficient historical data to determine root cause.",
            "confidence": 0,
            "recommended_fix": [
                "Investigate the system logs.",
                "Reproduce the issue locally."
            ],
        }

    # 1. Derive Severity (Most frequent severity among top 3 bugs)
    severities = [b.get("severity", "").lower() for b in historical_bugs[:3]]
    severity_map = {
        "critical": "Critical", "blocker": "Critical", 
        "major": "High", "high": "High",
        "normal": "Medium", "medium": "Medium",
        "minor": "Low", "trivial": "Low", "enhancement": "Low"
    }
    
    mapped_severities = [severity_map.get(s, "Medium") for s in severities if s]
    if mapped_severities:
        severity = max(set(mapped_severities), key=mapped_severities.count)
    else:
        severity = "Medium"

    # 2. Derive Confidence (Based on average similarity of top 2 bugs)
    top_similarities = [b.get("similarity", 0) for b in historical_bugs[:2]]
    confidence = sum(top_similarities) // max(1, len(top_similarities))

    # 3. Categorization (Rule-based on user text keywords)
    user_text_lower = user_text.lower()
    if "nullpointerexception" in user_text_lower or "null reference" in user_text_lower:
        category = "Runtime Exception"
        root_cause = "The application attempts to access an object before it has been initialized or after it has been cleared."
        fixes = [
            "Initialize the object before invoking methods.",
            "Add defensive null-check validations.",
            "Review the lifecycle of the affected component."
        ]
    elif "segmentation fault" in user_text_lower or "segfault" in user_text_lower:
        category = "Memory Violation"
        root_cause = "The process attempted to access a memory boundary it did not have permissions for, likely a dangling pointer."
        fixes = [
            "Run the application through a memory profiler (e.g., Valgrind).",
            "Check for uninitialized or freed pointer dereferences.",
            "Verify thread safety on shared memory resources."
        ]
    elif "timeout" in user_text_lower or "connection refused" in user_text_lower:
        category = "Network / Timeout"
        root_cause = "A downstream service or database failed to respond within the configured timeout window."
        fixes = [
            "Increase the client timeout configuration.",
            "Implement exponential backoff and retry logic.",
            "Check the health of the downstream dependency."
        ]
    elif "deadlock" in user_text_lower:
        category = "Concurrency / Deadlock"
        root_cause = "Two or more threads are blocked forever, waiting for each other to release locks."
        fixes = [
            "Ensure locks are always acquired in a consistent, global order.",
            "Use lock timeouts instead of infinite blocking.",
            "Review thread dumps to identify the blocked resources."
        ]
    else:
        category = "General Defect"
        root_cause = "Based on historical patterns, this is likely a logic error within the affected component."
        fixes = [
            "Review the recent commits affecting this component.",
            "Add detailed debug logging around the failure point.",
            "Write a unit test to reliably reproduce the failure."
        ]

    return {
        "severity": severity,
        "category": category,
        "root_cause": root_cause,
        "confidence": confidence,
        "recommended_fix": fixes,
    }
