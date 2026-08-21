"""
test_fallback_mode.py

Integration tests using mocked LLM behavior to verify graceful degradation.
"""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_llm_unavailable_fallback():
    payload = {
        "title": "Fallback Test",
        "description": "This should hit fallback because LLM is mocked out.",
        "stack_trace": "java.lang.NullPointerException",
    }

    # Simulate LLM returning None (e.g. timeout, unparseable json, or simply disabled)
    with patch("agents.root_cause_agent.is_llm_configured", return_value=True), \
         patch("agents.root_cause_agent.generate_completion", return_value=None), \
         patch("agents.remediation_agent.is_llm_configured", return_value=True), \
         patch("agents.remediation_agent.generate_completion", return_value=None):
        
        response = client.post("/submit-bug", data=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    
    # Root Cause should be successful, but populated deterministically
    rc = next(a for a in data["agent_executions"] if a["name"] == "Root Cause Agent")
    assert rc["status"] == "Completed"
    assert "Null Pointer" in rc["final_output"]["category"]
    
    # Remediation should be successful, populated deterministically
    rem = next(a for a in data["agent_executions"] if a["name"] == "Remediation Agent")
    assert rem["status"] == "Completed"
    assert any("fallback" in w.lower() for w in rem["warnings"])

def test_llm_exception_fallback():
    payload = {
        "title": "Fallback Exception Test",
        "description": "This should hit fallback because LLM raises exception.",
    }

    # Simulate LLM raising an exception
    with patch("agents.root_cause_agent.is_llm_configured", return_value=True), \
         patch("agents.root_cause_agent.generate_completion", side_effect=Exception("API Error")), \
         patch("agents.remediation_agent.is_llm_configured", return_value=True), \
         patch("agents.remediation_agent.generate_completion", side_effect=Exception("API Error")):
        
        response = client.post("/submit-bug", data=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
