"""
test_api_submit_bug.py

End-to-end API test for POST /submit-bug endpoint.
Verifies HTTP 200, response schema integrity, backward compatibility,
agent explainability metadata, and execution timeline.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_submit_bug_endpoint():
    payload = {
        "title": "NullPointerException in UserService",
        "description": "User login fails with NullPointerException when username is null.",
        "stack_trace": """java.lang.NullPointerException: Cannot invoke String.equals(Object)
    at com.example.auth.UserService.validateUsername(UserService.java:45)
    at com.example.auth.UserService.login(UserService.java:28)
    at com.example.App.main(App.java:14)""",
    }

    response = client.post("/submit-bug", data=payload)
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

    data = response.json()
    print("\n--- /submit-bug API Response Verified ---")
    print(f"Status: {data.get('status')}")
    print(f"Submission ID: {data.get('submission_id')}")

    # 1. Backward-compatible analysis
    assert "analysis" in data, "Missing 'analysis' field"
    analysis = data["analysis"]
    assert "severity" in analysis, "Missing 'severity' in analysis"
    assert "category" in analysis, "Missing 'category' in analysis"
    assert "root_cause" in analysis, "Missing 'root_cause' in analysis"
    assert "confidence" in analysis, "Missing 'confidence' in analysis"
    assert "recommended_fix" in analysis, "Missing 'recommended_fix' in analysis"
    print(f"Analysis: severity={analysis['severity']}, category={analysis['category']}, confidence={analysis['confidence']}%")

    # 2. Historical bugs (RAG)
    assert "historical_bugs" in data, "Missing 'historical_bugs'"
    print(f"Historical Bugs Retrieved: {len(data['historical_bugs'])}")

    # 3. Agent Executions (Explainability)
    assert "agent_executions" in data, "Missing 'agent_executions'"
    agent_executions = data["agent_executions"]
    assert len(agent_executions) >= 5, f"Expected at least 5 agent executions, got {len(agent_executions)}"
    
    agent_names = [a["name"] for a in agent_executions]
    assert "Triage Agent" in agent_names, "Missing Triage Agent execution"
    assert "Log Analysis Agent" in agent_names, "Missing Log Analysis Agent execution"
    assert "Root Cause Agent" in agent_names, "Missing Root Cause Agent execution"
    assert "Duplicate Detection Agent" in agent_names, "Missing Duplicate Detection Agent execution"
    assert "Remediation Agent" in agent_names, "Missing Remediation Agent execution"

    # Regression test: verify chronological execution order in the response
    dup_index = agent_names.index("Duplicate Detection Agent")
    rc_index = agent_names.index("Root Cause Agent")
    assert dup_index < rc_index, f"Regression: Duplicate Detection (index {dup_index}) must appear before Root Cause (index {rc_index}) in agent_executions"

    for agent in agent_executions:
        print(f"\n[Agent: {agent['name']}]")
        print(f"  Status: {agent['status']}")
        print(f"  Execution Time: {agent['execution_time_ms']} ms")
        print(f"  Inputs: {agent['inputs']}")
        print(f"  Decision Process: {agent['decision_process'][:80]}...")
        print(f"  Evidence Used: {agent['evidence_used']}")
        print(f"  Warnings: {agent['warnings']}")
        print(f"  Final Output Keys: {list(agent['final_output'].keys())}")

        assert "status" in agent
        assert "execution_time_ms" in agent
        assert "inputs" in agent
        assert "decision_process" in agent
        assert "evidence_used" in agent
        assert "warnings" in agent
        assert "final_output" in agent

    # 4. Execution Timeline
    assert "execution_timeline" in data, "Missing 'execution_timeline'"
    timeline = data["execution_timeline"]
    assert "retrieval_ms" in timeline
    assert "triage_ms" in timeline
    assert "log_analysis_ms" in timeline
    assert "storage_ms" in timeline
    assert "total_ms" in timeline

    print("\n[Execution Timeline]")
    print(f"  Retrieval:    {timeline['retrieval_ms']} ms")
    print(f"  Triage:       {timeline['triage_ms']} ms")
    print(f"  Log Analysis: {timeline['log_analysis_ms']} ms")
    print(f"  Storage:      {timeline['storage_ms']} ms")
    print(f"  Total:        {timeline['total_ms']} ms")

    print("\n[PASS] End-to-end /submit-bug validation successful!\n")


if __name__ == "__main__":
    test_submit_bug_endpoint()
