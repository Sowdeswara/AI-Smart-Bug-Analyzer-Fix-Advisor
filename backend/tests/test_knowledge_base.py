import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import sqlite3

from main import app
from services.knowledge_service import DB_PATH

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    # Setup test DB with mock records
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        submission_id TEXT UNIQUE NOT NULL,
        title TEXT,
        severity TEXT,
        priority TEXT,
        affected_component TEXT,
        language TEXT,
        exception_type TEXT,
        failure_point TEXT,
        framework TEXT,
        duplicate_classification TEXT,
        composite_score INTEGER,
        vector_similarity INTEGER,
        root_cause_category TEXT,
        root_cause_confidence INTEGER,
        remediation_strategy TEXT,
        total_execution_time_ms REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    # Insert valid record
    cursor.execute("""
    INSERT OR REPLACE INTO submissions (
        submission_id, title, severity, affected_component, language, 
        duplicate_classification, root_cause_confidence, exception_type
    ) VALUES (
        'valid-123', 'Valid Bug', 'S2 - Critical', 'Database', 'Java',
        'Unique Defect', 95, 'NullPointerException'
    )
    """)
    # Insert duplicate record
    cursor.execute("""
    INSERT OR REPLACE INTO submissions (
        submission_id, duplicate_classification, root_cause_confidence
    ) VALUES (
        'dup-123', 'Confirmed Duplicate', 95
    )
    """)
    # Insert low confidence record
    cursor.execute("""
    INSERT OR REPLACE INTO submissions (
        submission_id, duplicate_classification, root_cause_confidence
    ) VALUES (
        'low-conf-123', 'Unique Defect', 40
    )
    """)
    conn.commit()
    conn.close()
    
    yield
    
    # Teardown
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    cursor.execute("DELETE FROM submissions WHERE submission_id IN ('valid-123', 'dup-123', 'low-conf-123')")
    conn.commit()
    conn.close()


def test_resolved_true_valid_resolution(setup_test_db):
    with patch("api.knowledge_base.background_ingestion") as mock_ingest:
        response = client.post("/knowledge-base/resolve", json={
            "submission_id": "valid-123",
            "resolved": True,
            "resolution_text": "Fixed by adding null check."
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "accepted"
        assert data["knowledge_base_status"] == "queued"
        mock_ingest.assert_called_once()

def test_resolved_false_rejected(setup_test_db):
    with patch("api.knowledge_base.background_ingestion") as mock_ingest:
        response = client.post("/knowledge-base/resolve", json={
            "submission_id": "valid-123",
            "resolved": False,
            "resolution_text": "Fixed by adding null check."
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "rejected"
        assert "not explicitly confirmed" in data["reason"]
        mock_ingest.assert_not_called()

def test_missing_resolution_text_rejected(setup_test_db):
    response = client.post("/knowledge-base/resolve", json={
        "submission_id": "valid-123",
        "resolved": True
    })
    # Pydantic should catch missing required field
    assert response.status_code == 422

def test_empty_resolution_text_rejected(setup_test_db):
    with patch("api.knowledge_base.background_ingestion") as mock_ingest:
        response = client.post("/knowledge-base/resolve", json={
            "submission_id": "valid-123",
            "resolved": True,
            "resolution_text": "   "
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "rejected"
        assert "must not be empty" in data["reason"]
        mock_ingest.assert_not_called()

def test_nonexistent_submission_rejected(setup_test_db):
    with patch("api.knowledge_base.background_ingestion") as mock_ingest:
        response = client.post("/knowledge-base/resolve", json={
            "submission_id": "invalid-404",
            "resolved": True,
            "resolution_text": "Fixed by adding null check."
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "rejected"
        assert "not found in database" in data["reason"]
        mock_ingest.assert_not_called()

def test_confirmed_duplicate_rejected(setup_test_db):
    with patch("api.knowledge_base.background_ingestion") as mock_ingest:
        response = client.post("/knowledge-base/resolve", json={
            "submission_id": "dup-123",
            "resolved": True,
            "resolution_text": "Fixed by adding null check."
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "rejected"
        assert "Confirmed Duplicate" in data["reason"]
        mock_ingest.assert_not_called()

def test_low_confidence_rejected(setup_test_db):
    with patch("api.knowledge_base.background_ingestion") as mock_ingest:
        response = client.post("/knowledge-base/resolve", json={
            "submission_id": "low-conf-123",
            "resolved": True,
            "resolution_text": "Fixed by adding null check."
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "rejected"
        assert "analytical quality" in data["reason"]
        mock_ingest.assert_not_called()

def test_successful_chromadb_upsert(setup_test_db):
    from services.knowledge_service import KnowledgeService
    service = KnowledgeService()
    
    with patch.object(service._embedder, "store_chunks", return_value=1) as mock_store:
        record = service._get_db_record("valid-123")
        result = service.ingest_to_chromadb("valid-123", "Fixed by adding null check.", record)
        
        assert result is True
        mock_store.assert_called_once()
        chunk = mock_store.call_args[0][0][0]
        assert chunk["chunk_id"] == "KB-valid-123"
        assert "=== CONFIRMED RESOLUTION ===" in chunk["text"]
        assert chunk["metadata"]["status"] == "RESOLVED"
        
def test_idempotent_repeated_resolution(setup_test_db):
    from services.knowledge_service import KnowledgeService
    service = KnowledgeService()
    
    with patch.object(service._embedder, "store_chunks", return_value=1) as mock_store:
        record = service._get_db_record("valid-123")
        # First call
        service.ingest_to_chromadb("valid-123", "Fixed by adding null check.", record)
        # Second call
        service.ingest_to_chromadb("valid-123", "Actually, fixed by adding optional check.", record)
        
        assert mock_store.call_count == 2
        # Verify the same chunk_id is used for both, ensuring idempotency in ChromaDB's upsert
        chunk1 = mock_store.call_args_list[0][0][0][0]
        chunk2 = mock_store.call_args_list[1][0][0][0]
        assert chunk1["chunk_id"] == "KB-valid-123"
        assert chunk2["chunk_id"] == "KB-valid-123"

def test_failed_embedding_upsert(setup_test_db):
    from services.knowledge_service import KnowledgeService
    service = KnowledgeService()
    
    with patch.object(service._embedder, "store_chunks", return_value=0) as mock_store:
        record = service._get_db_record("valid-123")
        result = service.ingest_to_chromadb("valid-123", "Fixed by adding null check.", record)
        
        # Result is False, meaning failure was handled gracefully
        assert result is False
        mock_store.assert_called_once()
        # Ensure SQLite record wasn't mutated or deleted
        assert service._get_db_record("valid-123") is not None
