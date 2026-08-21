"""
test_analytics_e2e.py

End-to-end test for Analytics integration.
Data is isolated so it does not pollute the production DB.
"""
import os
import sys
import tempfile
import pytest
import sqlite3
import json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from main import app
import services.storage_service

client = TestClient(app)

@pytest.fixture(autouse=True)
def isolated_db():
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "analytics.db"
    
    with patch("services.storage_service.DB_PATH", db_path):
        services.storage_service.init_db()
        yield db_path
        
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)

def inject_mock_submission(sub_id, severity, component, exception, dup_class):
    conn = services.storage_service._get_connection()
    conn.execute(
        """INSERT INTO submissions 
        (submission_id, severity, affected_component, exception_type, duplicate_classification) 
        VALUES (?, ?, ?, ?, ?)""",
        (sub_id, severity, component, exception, dup_class)
    )
    conn.commit()
    conn.close()

def test_analytics_e2e():
    # Inject 3 sample bugs directly into the isolated DB
    inject_mock_submission("bug-1", "S1 - Critical", "Auth", "NullPointerException", "Unique Defect")
    inject_mock_submission("bug-2", "S2 - Major", "Database", "SQLTimeoutException", "Potential Duplicate")
    inject_mock_submission("bug-3", "S1 - Critical", "Auth", "NullPointerException", "Confirmed Duplicate")

    response = client.get("/analytics")
    assert response.status_code == 200
    
    payload = response.json()
    assert "data" in payload
    data = payload["data"]
    assert data["total_submissions"] == 3
    
    # Check severity distribution
    assert data["severity_distribution"]["S1 - Critical"] == 2
    assert data["severity_distribution"]["S2 - Major"] == 1
    
    # Check component distribution
    assert data["top_components"]["Auth"] == 2
    assert data["top_components"]["Database"] == 1
    
    # Check exception distribution
    assert data["top_exceptions"]["NullPointerException"] == 2
    
    # Check duplicate distribution
    assert data["duplicate_distribution"]["Unique Defect"] == 1
    assert data["duplicate_distribution"]["Confirmed Duplicate"] == 1
