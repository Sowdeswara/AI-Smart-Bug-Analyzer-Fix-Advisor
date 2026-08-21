"""
test_full_pipeline.py

E2E/Integration test for the full /submit-bug pipeline.
Verifies all agents execute in correct order and storage completes.
LLMs are mocked to ensure deterministic, key-less automation.
"""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_full_pipeline_e2e():
    payload = {
        "title": "NullPointerException in OrderService",
        "description": "App crashes when processing order.",
        "stack_trace": "java.lang.NullPointerException\n\tat com.shop.OrderService.process(OrderService.java:45)",
    }

    mock_llm_response = """
    {
        "root_cause_hypothesis": "Mocked LLM Root Cause",
        "contributing_factors": ["Factor A"],
        "supporting_historical_evidence": ["Evidence 1"],
        "reasoning": "Mocked reasoning",
        "decision_process": "Mocked decision process",
        "evidence_used": ["Evidence"]
    }
    """

    mock_remediation_response = """
    {
        "remediation_strategy": "Mocked Strategy",
        "proposed_fix": "Mocked fix details",
        "verification_plan": "Mocked verification",
        "impact_risk_assessment": "Low",
        "decision_process": "Mocked decision",
        "evidence_used": ["Evidence"]
    }
    """

    # We mock LLM to prevent real network calls and avoid needing an API key
    with patch("agents.root_cause_agent.is_llm_configured", return_value=True), \
         patch("agents.root_cause_agent.generate_completion", return_value=mock_llm_response), \
         patch("agents.remediation_agent.is_llm_configured", return_value=True), \
         patch("agents.remediation_agent.generate_completion", return_value=mock_remediation_response):
        
        response = client.post("/submit-bug", data=payload)
        
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    data = response.json()
    assert data["status"] == "success"
    
    agent_executions = data.get("agent_executions", [])
    assert len(agent_executions) >= 5
    
    # Verify execution timeline is populated
    timeline = data.get("execution_timeline", {})
    assert "retrieval_ms" in timeline
    assert "storage_ms" in timeline
    assert "total_ms" in timeline
    
    # Verify actual API agent_executions response order matches the chronological execution
    agent_names = [a["name"] for a in agent_executions]
    expected_order = [
        "Triage Agent",
        "Log Analysis Agent",
        "Duplicate Detection Agent",
        "Root Cause Agent",
        "Remediation Agent"
    ]
    
    # Extract the subset of agent names we care about and check their order
    actual_order = [name for name in agent_names if name in expected_order]
    assert actual_order == expected_order, f"Order mismatch: {actual_order} != {expected_order}"

if __name__ == "__main__":
    test_full_pipeline_e2e()
