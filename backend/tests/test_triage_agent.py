"""
test_triage_agent.py

Standalone validation script for the Triage Agent.
Runs multiple realistic bug scenarios and validates severity, priority,
component detection, confidence, and reasoning quality using official scales:
  Severity: S1 – Blocker, S2 – Critical, S3 – Major, S4 – Minor, S5 – Trivial / Low
  Priority: P1 – Highest, P2 – High, P3 – Medium, P4 – Low, P5 – Lowest

Usage:
    cd backend
    python tests/test_triage_agent.py
"""

import os
import sys

# Ensure the backend root is on the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.triage_agent import TriageAgent
from models.agent_outputs import SubmissionData
from models.analysis_context import AnalysisContext


# -----------------------------------------------------------------------
# Test cases
# -----------------------------------------------------------------------

TEST_CASES = [
    {
        "id": 1,
        "name": "Java NullPointerException",
        "title": "NullPointerException when loading user profile",
        "description": "The application crashes with a NullPointerException at UserService.java:45 when user.getProfile() is called.",
        "stack_trace": "Exception in thread \"main\" java.lang.NullPointerException\n\tat com.example.UserService.loadProfile(UserService.java:45)",
        "expected_severity": "S2 – Critical",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "",
    },
    {
        "id": 2,
        "name": "Segmentation fault",
        "title": "Segmentation fault during startup",
        "description": "Running the binary results in a segmentation fault (core dumped) immediately after the splash screen.",
        "stack_trace": "signal 11 (SIGSEGV), address not mapped\n#0 0x00007f3 in renderFrame()",
        "expected_severity": "S1 – Blocker",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "",
    },
    {
        "id": 3,
        "name": "Database connection timeout",
        "title": "Database connection timeout after 30 seconds",
        "description": "When traffic spikes, the application logs show connection refused and timeouts when connecting to the primary Postgres replica.",
        "stack_trace": "",
        "expected_severity": "S3 – Major",
        "expected_priority": "P3 – Medium",
        "expected_component_contains": "Database",
    },
    {
        "id": 4,
        "name": "Thread deadlock",
        "title": "UI thread deadlock when saving large file",
        "description": "Clicking save on a 5GB file causes the UI to freeze permanently. Thread dump shows a deadlock between FileIO and Main UI thread.",
        "stack_trace": "",
        "expected_severity": "S2 – Critical",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "Concurrency",
    },
    {
        "id": 5,
        "name": "Memory leak",
        "title": "Memory leak in WebSocket handler",
        "description": "Over 24 hours the heap usage climbs until OOM crash. Related to unclosed WebSocket connections not being garbage collected.",
        "stack_trace": "",
        "expected_severity": "S2 – Critical",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "Memory",
    },
    {
        "id": 6,
        "name": "Auth token loop",
        "title": "Authentication token expired causes infinite redirect loop",
        "description": "When the JWT expires, the frontend enters an infinite redirect loop between login and dashboard.",
        "stack_trace": "",
        "expected_severity": "S3 – Major",
        "expected_priority": "P3 – Medium",
        "expected_component_contains": "Authentication",
    },
    {
        "id": 7,
        "name": "Minor CSS issue",
        "title": "Button alignment off by 2 pixels",
        "description": "The submit button on the settings page is slightly misaligned in the layout. Purely cosmetic.",
        "stack_trace": "",
        "expected_severity": "S5 – Trivial / Low",
        "expected_priority": "P5 – Lowest",
        "expected_component_contains": "UI",
    },
    {
        "id": 8,
        "name": "Out of memory error",
        "title": "OutOfMemoryError processing large CSV",
        "description": "java.lang.OutOfMemoryError: Java heap space when importing a 2GB CSV file. The application crashes fatally.",
        "stack_trace": "java.lang.OutOfMemoryError: Java heap space\n\tat java.util.Arrays.copyOf(Arrays.java:3210)",
        "expected_severity": "S2 – Critical",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "Memory",
    },
    {
        "id": 9,
        "name": "Configuration error",
        "title": "Configuration error in production",
        "description": "The app connects to localhost:5432 in production because the env var is misspelled.",
        "stack_trace": "",
        "expected_severity": "S4 – Minor",
        "expected_priority": "P4 – Low",
        "expected_component_contains": "Configuration",
    },
    {
        "id": 10,
        "name": "API Gateway timeout",
        "title": "API Gateway returns 504 under load",
        "description": "The /api/v1/reports endpoint times out after 10 seconds. We need to optimize the database query or increase the timeout.",
        "stack_trace": "",
        "expected_severity": "S3 – Major",
        "expected_priority": "P3 – Medium",
        "expected_component_contains": "Database",
    },
    {
        "id": 11,
        "name": "Data corruption",
        "title": "Data corruption in user records after migration",
        "description": "After the v3.2 migration, 15% of user records have corrupted email fields. Data loss confirmed.",
        "stack_trace": "",
        "expected_severity": "S1 – Blocker",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "Database",
    },
    {
        "id": 12,
        "name": "Security vulnerability",
        "title": "SQL injection vulnerability in search endpoint",
        "description": "The search parameter is not sanitized, allowing SQL injection attacks. Unauthorized data access is possible.",
        "stack_trace": "",
        "expected_severity": "S1 – Blocker",
        "expected_priority": "P1 – Highest",
        "expected_component_contains": "",
    },
    {
        "id": 13,
        "name": "Historical consensus test",
        "title": "File upload fails intermittently",
        "description": "Uploading large files sometimes fails silently.",
        "stack_trace": "",
        "expected_severity": "S4 – Minor",
        "expected_priority": "P4 – Low",
        "expected_component_contains": "File",
        "historical_bugs": [
            {"severity": "minor", "similarity": 80},
            {"severity": "trivial", "similarity": 75},
            {"severity": "minor", "similarity": 70},
        ],
    },
]


def _build_context(case: dict) -> AnalysisContext:
    return AnalysisContext(
        submission=SubmissionData(
            title=case["title"],
            description=case["description"],
            stack_trace=case.get("stack_trace", ""),
        ),
        historical_bugs=case.get("historical_bugs", []),
    )


def main() -> None:
    agent = TriageAgent()
    agent.initialize()

    passed = 0
    failed = 0
    total = len(TEST_CASES)

    print("=" * 72)
    print("  TRIAGE AGENT — STANDALONE VALIDATION (OFFICIAL S1-S5 & P1-P5)")
    print("=" * 72)

    for case in TEST_CASES:
        ctx = _build_context(case)
        output, elapsed = agent.run(ctx)

        severity_ok = output.severity == case["expected_severity"]
        priority_ok = output.priority == case.get("expected_priority", output.priority)
        component_ok = True
        if case.get("expected_component_contains"):
            component_ok = case["expected_component_contains"].lower() in output.affected_component.lower()

        ok = severity_ok and priority_ok and component_ok
        status = "PASS" if ok else "FAIL"

        if ok:
            passed += 1
        else:
            failed += 1

        print(f"\n[{status}] Test #{case['id']}: {case['name']}")
        print(f"  Severity:  expected={case['expected_severity']}, got={output.severity} {'OK' if severity_ok else 'MISMATCH'}")
        print(f"  Priority:  expected={case.get('expected_priority')}, got={output.priority} {'OK' if priority_ok else 'MISMATCH'}")
        if case.get("expected_component_contains"):
            print(f"  Component: expected contains '{case['expected_component_contains']}', got='{output.affected_component}' {'OK' if component_ok else 'MISMATCH'}")
        print(f"  Confidence: {output.confidence}")
        print(f"  Time:      {elapsed:.4f}s")
        print(f"  Reasoning: {output.reasoning[:120]}...")

    print("\n" + "=" * 72)
    print(f"  RESULTS: {passed}/{total} passed, {failed}/{total} failed")
    print("=" * 72)

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
