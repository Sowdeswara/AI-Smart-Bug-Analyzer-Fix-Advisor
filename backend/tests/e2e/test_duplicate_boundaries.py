"""
test_duplicate_boundaries.py

Validates the boundary conditions for Duplicate Detection agent using mocked
retrieval data.
"""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from fastapi.testclient import TestClient
from main import app
from models.agent_outputs import MatchingFactors

client = TestClient(app)

def submit_with_mocked_factors(vec_sim: float, include_supporting_factors: bool = False):
    payload = {
        "title": "Test Title",
        "description": "Test Description",
        "stack_trace": "java.lang.NullPointerException" if include_supporting_factors else "java.lang.IllegalArgumentException",
    }

    mock_bug = {
        "bug_id": "TEST-100",
        "project": "Test",
        "summary": "Test Summary",
        "similarity": int(vec_sim * 100),
        "severity": "High",
        "status": "Closed",
        "resolution": "Fixed",
        "component": "Backend",
        "exception_type": "java.lang.NullPointerException",
        "failing_class": "com.Test"
    }

    mock_meta = {"query_time_ms": 0.0, "retrieved_count": 1, "embedding_model": "test"}

    with patch("orchestrator.agent_orchestrator.retrieve_similar_bugs", return_value=([mock_bug], mock_meta)), \
         patch("agents.root_cause_agent.is_llm_configured", return_value=False), \
         patch("agents.remediation_agent.is_llm_configured", return_value=False):
        
        response = client.post("/submit-bug", data=payload)
        return response.json()

def test_potential_duplicate_boundary():
    # composite 60%+ -> Potential Duplicate
    data = submit_with_mocked_factors(0.72, include_supporting_factors=False)
    dup = next(a for a in data["agent_executions"] if a["name"] == "Duplicate Detection Agent")
    assert dup["final_output"]["classification_verdict"] == "Potential Duplicate"

def test_unique_defect_boundary():
    # composite <60% -> Unique Defect
    data = submit_with_mocked_factors(0.599, include_supporting_factors=False)
    dup = next(a for a in data["agent_executions"] if a["name"] == "Duplicate Detection Agent")
    assert dup["final_output"]["classification_verdict"] == "Unique Defect"

def test_confirmed_duplicate_vector_sim():
    # vector similarity 88%+ -> Confirmed Duplicate
    data = submit_with_mocked_factors(0.885, include_supporting_factors=False)
    dup = next(a for a in data["agent_executions"] if a["name"] == "Duplicate Detection Agent")
    assert dup["final_output"]["classification_verdict"] == "Confirmed Duplicate"

def test_confirmed_duplicate_composite():
    # composite >=80% + supporting factor -> Confirmed Duplicate
    data = submit_with_mocked_factors(0.85, include_supporting_factors=True)
    dup = next(a for a in data["agent_executions"] if a["name"] == "Duplicate Detection Agent")
    assert dup["final_output"]["classification_verdict"] == "Confirmed Duplicate"

def test_no_historical_matches():
    payload = {
        "title": "Test Title",
        "description": "Test Description",
    }
    mock_meta = {"query_time_ms": 0.0, "retrieved_count": 0, "embedding_model": "test"}
    with patch("orchestrator.agent_orchestrator.retrieve_similar_bugs", return_value=([], mock_meta)), \
         patch("agents.root_cause_agent.is_llm_configured", return_value=False), \
         patch("agents.remediation_agent.is_llm_configured", return_value=False):
        response = client.post("/submit-bug", data=payload)
    
    data = response.json()
    dup = next(a for a in data["agent_executions"] if a["name"] == "Duplicate Detection Agent")
    assert dup["final_output"]["classification_verdict"] == "Unique Defect"
