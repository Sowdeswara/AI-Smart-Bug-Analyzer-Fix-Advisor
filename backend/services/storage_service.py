import sqlite3
import json
from pathlib import Path
from typing import Dict, Any

from config import settings
from models.analysis_context import AnalysisContext
from utils.logger import get_logger

logger = get_logger(__name__)

DB_PATH = settings.DATA_DIR / "analytics.db"


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the analytics database schema."""
    schema = """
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
    """
    try:
        conn = _get_connection()
        with conn:
            conn.execute(schema)
        conn.close()
        logger.info("StorageService: Analytics database initialized at %s", DB_PATH)
    except Exception as e:
        logger.error("Failed to initialize database: %s", e)


# Initialize DB on module load
init_db()


def save_analysis_result(context: AnalysisContext) -> None:
    """
    Persists the AnalysisContext to the SQLite database for Milestone 4 analytics.
    """
    logger.info("StorageService: Saving analysis for '%s'...", context.submission.title)
    
    # Extract fields safely
    sub = context.submission
    triage = context.triage
    log = context.log_analysis
    dup = context.duplicate_detection
    rc = context.root_cause
    rem = context.remediation

    # Calculate total execution time
    total_time = sum(t.execution_time_ms for t in context.agent_timings) if context.agent_timings else 0.0

    # Handle optional duplicate scores
    comp_score = None
    vec_sim = None
    if dup:
        if dup.matching_factors:
            comp_score = dup.matching_factors.composite_score
            vec_sim = dup.matching_factors.vector_similarity
        else:
            comp_score = dup.similarity_score
            
        # Extract highest vector similarity from history if still null
        if vec_sim is None and context.historical_bugs and len(context.historical_bugs) > 0:
            # Assumes historical_bugs is sorted by similarity desc
            vec_sim = context.historical_bugs[0].get("similarity")

    query = """
    INSERT INTO submissions (
        submission_id, title, severity, priority, affected_component,
        language, exception_type, failure_point, framework,
        duplicate_classification, composite_score, vector_similarity,
        root_cause_category, root_cause_confidence, remediation_strategy,
        total_execution_time_ms
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(submission_id) DO UPDATE SET
        severity=excluded.severity,
        priority=excluded.priority,
        affected_component=excluded.affected_component,
        language=excluded.language,
        exception_type=excluded.exception_type,
        failure_point=excluded.failure_point,
        framework=excluded.framework,
        duplicate_classification=excluded.duplicate_classification,
        composite_score=excluded.composite_score,
        vector_similarity=excluded.vector_similarity,
        root_cause_category=excluded.root_cause_category,
        root_cause_confidence=excluded.root_cause_confidence,
        remediation_strategy=excluded.remediation_strategy,
        total_execution_time_ms=excluded.total_execution_time_ms
    """
    
    params = (
        sub.submission_id,
        sub.title,
        triage.severity if triage else "Unknown",
        triage.priority if triage else "Unknown",
        triage.affected_component if triage else "Unknown",
        log.language if log else "Unknown",
        log.exception_type if log else "Unknown",
        log.failure_point if log else "Unknown",
        log.framework if log else "Unknown",
        dup.classification_verdict if dup else "Unique Defect",
        comp_score,
        vec_sim,
        rc.category if rc else "Unknown",
        rc.confidence if rc else 0,
        rem.remediation_strategy if rem else "Unknown",
        total_time
    )

    try:
        conn = _get_connection()
        with conn:
            conn.execute(query, params)
        conn.close()
        logger.info("StorageService: Analysis successfully saved to database.")
    except Exception as e:
        logger.error("StorageService: Database insert failed: %s", e)

def get_analytics_summary() -> Dict[str, Any]:
    """Retrieves aggregated analytics from the database."""
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        
        # Total submissions
        cursor.execute("SELECT COUNT(*) FROM submissions")
        total = cursor.fetchone()[0]
        
        if total == 0:
            conn.close()
            return {"total_submissions": 0}
            
        # Aggregations
        def fetch_counts(query: str) -> Dict[str, int]:
            cursor.execute(query)
            return {row[0]: row[1] for row in cursor.fetchall() if row[0]}

        severity_dist = fetch_counts("SELECT severity, COUNT(*) FROM submissions GROUP BY severity")
        priority_dist = fetch_counts("SELECT priority, COUNT(*) FROM submissions GROUP BY priority")
        component_dist = fetch_counts("SELECT affected_component, COUNT(*) FROM submissions GROUP BY affected_component ORDER BY COUNT(*) DESC LIMIT 10")
        exception_dist = fetch_counts("SELECT exception_type, COUNT(*) FROM submissions GROUP BY exception_type ORDER BY COUNT(*) DESC LIMIT 10")
        root_cause_dist = fetch_counts("SELECT root_cause_category, COUNT(*) FROM submissions GROUP BY root_cause_category ORDER BY COUNT(*) DESC LIMIT 10")
        duplicate_dist = fetch_counts("SELECT duplicate_classification, COUNT(*) FROM submissions GROUP BY duplicate_classification")
        language_dist = fetch_counts("SELECT language, COUNT(*) FROM submissions GROUP BY language")
        
        cursor.execute("SELECT AVG(total_execution_time_ms) FROM submissions")
        avg_exec_time = cursor.fetchone()[0]
        
        conn.close()
        return {
            "total_submissions": total,
            "severity_distribution": severity_dist,
            "priority_distribution": priority_dist,
            "top_components": component_dist,
            "top_exceptions": exception_dist,
            "top_root_causes": root_cause_dist,
            "duplicate_distribution": duplicate_dist,
            "language_distribution": language_dist,
            "avg_execution_time_ms": round(avg_exec_time, 2) if avg_exec_time else 0.0
        }
    except Exception as e:
        logger.error("StorageService: Failed to retrieve analytics: %s", e)
        return {"total_submissions": 0, "error": str(e)}
