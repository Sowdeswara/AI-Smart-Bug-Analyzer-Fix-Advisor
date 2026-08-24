"""
test_knowledge_growth_e2e.py

End-to-end test for POST /knowledge-base/resolve.
Validates the quality gates, the queued response, and background ChromaDB ingestion.
Data is isolated so it does not pollute the production DB.
"""
import os
import sys
import tempfile
import pytest
import shutil
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from config import settings
temp_dir = tempfile.mkdtemp()
settings.DATA_DIR = Path(temp_dir)
settings.CHROMA_DIR = Path(temp_dir) / "chroma_db"
import os
os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_DIR, exist_ok=True)

import services.storage_service
from data_pipeline.embedder import EmbeddingManager
from main import app
from fastapi.testclient import TestClient

client = TestClient(app)

@pytest.fixture(autouse=True)
def isolated_db():
    db_path = Path(temp_dir) / "analytics.db"
    
    with patch("services.storage_service.DB_PATH", db_path), \
         patch("services.knowledge_service.DB_PATH", db_path):
        services.storage_service.init_db()
        yield db_path

def teardown_module(module):
    shutil.rmtree(temp_dir, ignore_errors=True)

def inject_mock_submission(sub_id: str, classification: str, confidence: int):
    conn = services.storage_service._get_connection()
    conn.execute(
        "INSERT INTO submissions (submission_id, duplicate_classification, root_cause_confidence) VALUES (?, ?, ?)",
        (sub_id, classification, confidence)
    )
    conn.commit()
    conn.close()

def test_kb_growth_valid_resolution():
    sub_id = "test-valid-sub"
    inject_mock_submission(sub_id, "Unique Defect", 85)

    payload = {
        "submission_id": sub_id,
        "resolved": True,
        "resolution_text": "Fixed by adding tests."
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "accepted"
    assert data["knowledge_base_status"] == "queued"

    # Background task should be completed synchronously in TestClient (FastAPI BackgroundTasks run after response in testing)
    # Let's verify ChromaDB ingestion using the actual embedder from the global service
    from api.knowledge_base import knowledge_service
    embedder = knowledge_service._embedder
    collection = embedder._chroma_client.get_or_create_collection(name="historical_bugs")
    results = collection.get(ids=[f"KB-{sub_id}"])
    
    assert len(results["ids"]) == 1, "ChromaDB ingestion did not complete successfully"
    doc = results["documents"][0]
    assert "=== CONFIRMED RESOLUTION ===" in doc
    assert "Fixed by adding tests." in doc

def test_kb_growth_idempotency():
    sub_id = "test-idempotency-sub"
    inject_mock_submission(sub_id, "Unique Defect", 85)

    payload = {
        "submission_id": sub_id,
        "resolved": True,
        "resolution_text": "First resolution text."
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    assert response.status_code == 200

    # Change resolution text and resubmit
    payload["resolution_text"] = "Updated resolution text."
    response2 = client.post("/knowledge-base/resolve", json=payload)
    assert response2.status_code == 200

    # Ensure idempotency: Only 1 record exists with updated text
    from api.knowledge_base import knowledge_service
    embedder = knowledge_service._embedder
    collection = embedder._chroma_client.get_or_create_collection(name="historical_bugs")
    results = collection.get(ids=[f"KB-{sub_id}"])
    
    assert len(results["ids"]) == 1, "Idempotency failed: Expected exactly 1 record"
    doc = results["documents"][0]
    assert "Updated resolution text." in doc

def test_kb_growth_rejection_resolved_false():
    sub_id = "test-rej-false"
    inject_mock_submission(sub_id, "Unique Defect", 85)

    payload = {
        "submission_id": sub_id,
        "resolved": False,
        "resolution_text": "Still working on it."
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

def test_kb_growth_rejection_empty_text():
    sub_id = "test-rej-empty"
    inject_mock_submission(sub_id, "Unique Defect", 85)

    payload = {
        "submission_id": sub_id,
        "resolved": True,
        "resolution_text": "   "
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

def test_kb_growth_rejection_duplicate():
    sub_id = "test-rej-dup"
    inject_mock_submission(sub_id, "Confirmed Duplicate", 85)

    payload = {
        "submission_id": sub_id,
        "resolved": True,
        "resolution_text": "Fixed."
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

def test_kb_growth_rejection_low_confidence():
    sub_id = "test-rej-low"
    inject_mock_submission(sub_id, "Unique Defect", 40)

    payload = {
        "submission_id": sub_id,
        "resolved": True,
        "resolution_text": "Fixed."
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

def test_kb_growth_rejection_nonexistent():
    payload = {
        "submission_id": "nonexistent-sub",
        "resolved": True,
        "resolution_text": "Fixed."
    }

    response = client.post("/knowledge-base/resolve", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
