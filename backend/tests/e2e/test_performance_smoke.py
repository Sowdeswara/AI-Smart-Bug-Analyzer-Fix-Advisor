"""
test_performance_smoke.py

Performance smoke test using 10 representative bug submissions.
Verifies no crashes, valid responses, consistent analytics, and no DB corruption.
"""
import os
import sys
import tempfile
import sqlite3
import pytest
import shutil
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from main import app
from fastapi.testclient import TestClient
import services.storage_service

client = TestClient(app)

@pytest.fixture(autouse=True)
def isolated_db():
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "analytics.db"
    
    with patch("services.storage_service.DB_PATH", db_path):
        services.storage_service.init_db()
        yield db_path
        
    shutil.rmtree(temp_dir, ignore_errors=True)

def test_performance_smoke():
    submissions = [
        {"title": f"Smoke Test {i}", "description": f"Desc {i}", "stack_trace": f"Exception {i}"}
        for i in range(10)
    ]

    responses = []

    # Mock LLMs and Retrieval to make it deterministic and fast
    mock_meta = {"query_time_ms": 0.0, "retrieved_count": 0, "embedding_model": "test"}
    with patch("orchestrator.agent_orchestrator.retrieve_similar_bugs", return_value=([], mock_meta)), \
         patch("agents.root_cause_agent.is_llm_configured", return_value=False), \
         patch("agents.remediation_agent.is_llm_configured", return_value=False):
        
        for payload in submissions:
            res = client.post("/submit-bug", data=payload)
            assert res.status_code == 200, "Smoke test crashed"
            responses.append(res.json())

    # Verify all 10 responses are valid
    for data in responses:
        assert data["status"] == "success"
        assert len(data["agent_executions"]) > 0

    # Verify Analytics remained consistent
    analytics_res = client.get("/analytics")
    assert analytics_res.status_code == 200
    analytics_data = analytics_res.json()["data"]
    assert analytics_data["total_submissions"] == 10

    # Check DB corruption
    conn = services.storage_service._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM submissions")
    count = cursor.fetchone()[0]
    conn.close()
    
    assert count == 10, "Database corruption detected"
