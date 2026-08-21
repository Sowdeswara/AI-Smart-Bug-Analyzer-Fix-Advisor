import os
import pytest
from fastapi.testclient import TestClient

from main import app
from services.storage_service import DB_PATH, init_db, _get_connection

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    init_db()
    with _get_connection() as conn:
        conn.execute("DELETE FROM submissions")
        conn.commit()
    yield
    with _get_connection() as conn:
        conn.execute("DELETE FROM submissions")
        conn.commit()

def insert_mock_submission(submission_id="test1", title="Test Title", severity="High", component="Auth"):
    with _get_connection() as conn:
        conn.execute(
            """INSERT INTO submissions 
               (submission_id, title, severity, priority, affected_component, 
                language, exception_type, failure_point, framework, 
                duplicate_classification, composite_score, vector_similarity, 
                root_cause_category, root_cause_confidence, remediation_strategy, 
                total_execution_time_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (submission_id, title, severity, "P1", component, "Java", "NullPointerException", 
             "Auth.java:10", "Spring", "Unique Defect", None, None, "Code Error", 90, 
             "Fix null check", 150.5)
        )

def test_analytics_empty_db():
    response = client.get("/analytics")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["total_submissions"] == 0

def test_analytics_aggregations():
    # Insert multiple submissions
    insert_mock_submission("s1", severity="High", component="Auth")
    insert_mock_submission("s2", severity="Medium", component="DB")
    insert_mock_submission("s3", severity="High", component="Auth")

    response = client.get("/analytics")
    assert response.status_code == 200
    data = response.json()["data"]
    
    assert data["total_submissions"] == 3
    assert data["severity_distribution"]["High"] == 2
    assert data["severity_distribution"]["Medium"] == 1
    assert data["top_components"]["Auth"] == 2
    assert data["top_components"]["DB"] == 1
    assert data["avg_execution_time_ms"] == 150.5
    assert data["duplicate_distribution"]["Unique Defect"] == 3
