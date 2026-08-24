"""
test_regression_guards.py

Architecture and regression tests verifying execution integrity.
"""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_regression_guards():
    payload = {
        "title": "Regression Guard Test",
        "description": "Verifies architectural invariants.",
        "stack_trace": "java.lang.NullPointerException",
    }

    # We spy on retrieve_similar_bugs to count executions
    mock_meta = {"query_time_ms": 0.0, "retrieved_count": 0, "embedding_model": "test"}
    with patch("orchestrator.agent_orchestrator.retrieve_similar_bugs", return_value=([], mock_meta)) as mock_retrieve, \
         patch("agents.root_cause_agent.is_llm_configured", return_value=False), \
         patch("agents.remediation_agent.is_llm_configured", return_value=False), \
         patch("services.knowledge_service.EmbeddingManager") as mock_embedder:
        
        response = client.post("/submit-bug", data=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    
    # 1. Verify RetrievalService executes exactly once
    assert mock_retrieve.call_count == 1, f"Retrieval executed {mock_retrieve.call_count} times instead of 1."

    # 2. Verify Agent execution order (Duplicate Detection before Root Cause before Remediation)
    agent_executions = data.get("agent_executions", [])
    agent_names = [a["name"] for a in agent_executions]
    
    dup_index = agent_names.index("Duplicate Detection Agent")
    rc_index = agent_names.index("Root Cause Agent")
    rem_index = agent_names.index("Remediation Agent")
    
    assert dup_index < rc_index, "Regression: Duplicate Detection executed after Root Cause."
    assert rc_index < rem_index, "Regression: Root Cause executed after Remediation."

    # 3. Verify Knowledge Base Growth never triggers during /submit-bug
    assert mock_embedder.called == False, "Regression: Knowledge Base Growth triggered during normal submit-bug."
