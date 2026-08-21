import sqlite3
from typing import Tuple, Optional

from config import settings
from utils.logger import get_logger
from data_pipeline.embedder import EmbeddingManager

logger = get_logger(__name__)

DB_PATH = settings.DATA_DIR / "analytics.db"


class KnowledgeService:
    def __init__(self):
        self._embedder = EmbeddingManager()

    def _get_db_record(self, submission_id: str) -> Optional[sqlite3.Row]:
        """Fetch the analysis record from SQLite."""
        try:
            conn = sqlite3.connect(str(DB_PATH))
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM submissions WHERE submission_id = ?", (submission_id,))
            record = cursor.fetchone()
            conn.close()
            return record
        except sqlite3.Error as e:
            logger.error("Database error in KnowledgeService: %s", e)
            return None

    def evaluate_quality_gate(self, submission_id: str, resolved: bool, resolution_text: str) -> Tuple[bool, str, Optional[sqlite3.Row]]:
        """
        Evaluates the strict quality gate for KB ingestion.
        Returns: (passed, reason, db_record)
        """
        if not resolved:
            return False, "Resolution was not explicitly confirmed (resolved=false).", None
            
        if not resolution_text or not resolution_text.strip():
            return False, "Resolution text must not be empty.", None

        record = self._get_db_record(submission_id)
        if not record:
            return False, "Submission ID not found in database.", None
            
        if record["duplicate_classification"] == "Confirmed Duplicate":
            return False, "Submission is classified as a Confirmed Duplicate.", record
            
        confidence = record["root_cause_confidence"]
        if confidence is None:
            return False, "Analysis analytical quality (missing root cause confidence) is too low.", record
            
        normalized_confidence = confidence * 100 if confidence <= 1.0 else confidence
        if normalized_confidence < 60:
            return False, f"Analysis analytical quality (root cause confidence {normalized_confidence}%) is too low.", record
            
        return True, "Passed", record

    def ingest_to_chromadb(self, submission_id: str, resolution_text: str, record: sqlite3.Row) -> bool:
        """
        Background task to perform the actual ingestion.
        """
        try:
            bug_id = f"KB-{submission_id}"
            
            # Reconstruct original technical context from available DB metadata
            context_parts = []
            if record['title']:
                context_parts.append(f"Title: {record['title']}")
            if record['exception_type'] and record['exception_type'] != "Unknown":
                context_parts.append(f"Exception: {record['exception_type']}")
            if record['failure_point'] and record['failure_point'] != "Unknown":
                context_parts.append(f"Failure Point: {record['failure_point']}")
            if record['affected_component'] and record['affected_component'] != "Unknown":
                context_parts.append(f"Component: {record['affected_component']}")
            if record['language'] and record['language'] != "Unknown":
                context_parts.append(f"Language: {record['language']}")
            if record['root_cause_category']:
                context_parts.append(f"Root Cause Category: {record['root_cause_category']}")
                
            original_context = "\n".join(context_parts)
            
            # Format the document text
            full_text = f"{original_context}\n\n=== CONFIRMED RESOLUTION ===\n{resolution_text}"
            
            # Create metadata
            resolution_preview = resolution_text[:100] + "..." if len(resolution_text) > 100 else resolution_text
            metadata = {
                "bug_id": bug_id,
                "source": "AI-Analyzer-Resolved",
                "title": record["title"] or "Resolved Bug",
                "severity": record["severity"] or "normal",
                "status": "RESOLVED",
                "resolution": resolution_preview,
                "component": record["affected_component"] or "Unknown"
            }
            
            chunk = {
                "chunk_id": bug_id,
                "text": full_text,
                "metadata": metadata
            }
            
            logger.info("Ingesting resolved bug %s into ChromaDB...", bug_id)
            stored_count = self._embedder.store_chunks([chunk])
            
            if stored_count > 0:
                logger.info("Successfully ingested bug %s into ChromaDB.", bug_id)
                return True
            else:
                logger.error("Failed to store chunks in ChromaDB for %s.", bug_id)
                return False
                
        except Exception as e:
            logger.exception("Exception during ChromaDB ingestion for %s: %s", submission_id, e)
            return False
