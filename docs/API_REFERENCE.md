# API Reference

The AI Bug Analyzer backend exposes RESTful API endpoints built on FastAPI.

---

## 1. `POST /submit-bug`

Submit a bug report with optional document attachments (PDF, DOCX, TXT, LOG). Executes the multi-agent analysis pipeline and returns structured triage, log analysis, duplicate detection, root cause, remediation, execution timeline, and explainability metadata.

### Request

- **Content-Type**: `multipart/form-data`

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | **Yes** | Short summary or error title |
| `description` | `string` | **Yes** | Detailed description of the defect, reproduction steps, or behavior |
| `stack_trace` | `string` | No | Pasted stack trace or log excerpt |
| `files` | `List[File]` | No | One or more attachments (`.pdf`, `.docx`, `.txt`, `.log`) |

### Response (`200 OK`)

```json
{
  "status": "success",
  "submission_id": "dc20527d7dbf4c5bb5007b826a9bcae2",
  "bug_title": "NullPointerException in UserService",
  "bug_description": "User login fails intermittently during authentication validation.",
  "stack_trace": "java.lang.NullPointerException: Cannot invoke String.equals(Object)\n    at com.example.auth.UserService.validateUsername(UserService.java:45)",
  "uploaded_files": [
    {
      "original_filename": "crash_report.pdf",
      "saved_filename": "95d561267c33-crash_report.pdf",
      "file_type": ".pdf",
      "size_bytes": 947,
      "extracted_text_preview": "Exception in thread \"main\" java.lang.NullPointerException..."
    }
  ],
  "combined_text": "...",
  "processed_text": "...",
  "message": "Bug submission processed successfully.",
  "analysis": {
    "severity": "S2 - Critical",
    "category": "Authentication",
    "root_cause": "The NullPointerException occurs because the method validateUsername attempts to call String.equals() on a null object reference.",
    "confidence": 85,
    "recommended_fix": [
      "Add defensive null-check validations before method invocation.",
      "Review input sanitization in the affected service component."
    ]
  },
  "agent_executions": [
    {
      "name": "Triage Agent",
      "status": "Completed",
      "execution_time_ms": 1.28,
      "execution_time_display": "1.28 ms",
      "inputs": "title, description",
      "decision_process": "1. Evaluated technical impact...\n2. Assigned official severity S2.",
      "evidence_used": ["Detected exception: NullPointerException (+30)"],
      "warnings": [],
      "final_output": {
        "severity": "S2 - Critical",
        "priority": "P1 - Highest",
        "confidence": 75,
        "affected_component": "Authentication"
      }
    },
    {
      "name": "Log Analysis Agent",
      "status": "Completed",
      "execution_time_ms": 0.15,
      "execution_time_display": "0.15 ms",
      "inputs": "stack_trace_length: 245",
      "decision_process": "1. Identified language: Java...\n2. Isolated failure point.",
      "evidence_used": ["Language: Java", "Exception: NullPointerException"],
      "warnings": [],
      "final_output": {
        "exception_type": "java.lang.NullPointerException",
        "failure_point": "UserService.validateUsername:45",
        "code_path": [
          "com.example.auth.UserService.validateUsername(UserService.java:45)"
        ]
      }
    },
    {
      "name": "Duplicate Detection Agent",
      "status": "Completed",
      "execution_time_ms": 0.25,
      "execution_time_display": "0.25 ms",
      "inputs": "historical_bugs: 5",
      "decision_process": "1. Extracted top candidates.\n2. Calculated multi-factor score.",
      "evidence_used": ["Candidate: Eclipse-12345 (Score: 89)"],
      "warnings": [],
      "final_output": {
        "classification_verdict": "Confirmed Duplicate",
        "composite_score": 89,
        "top_candidate": "Eclipse-12345"
      }
    },
    {
      "name": "Root Cause Agent",
      "status": "Completed",
      "execution_time_ms": 2500.0,
      "execution_time_display": "2500.00 ms",
      "inputs": "triage, log_analysis",
      "decision_process": "1. Structured context for LLM.\n2. Inferred causal relationship.",
      "evidence_used": ["LLM Inference"],
      "warnings": [],
      "final_output": {
        "root_cause": "The NullPointerException occurs because the method validateUsername attempts to call String.equals() on a null object reference.",
        "category": "Authentication",
        "confidence": 85,
        "indicators": ["NullPointerException", "validateUsername"],
        "contributing_factors": ["Missing validation"]
      }
    },
    {
      "name": "Remediation Agent",
      "status": "Completed",
      "execution_time_ms": 2800.0,
      "execution_time_display": "2800.00 ms",
      "inputs": "root_cause_hypothesis",
      "decision_process": "1. Evaluated root cause.\n2. Generated proposed fix.",
      "evidence_used": ["LLM Generated Strategy"],
      "warnings": [],
      "final_output": {
        "strategy": "Implement defensive programming.",
        "proposed_fix": "Add a null check:\n```java\nif (username == null) return false;\n```",
        "verification_plan": "Run unit tests covering null inputs.",
        "confidence": 90,
        "potential_risks": "None expected."
      }
    }
  ],
  "execution_timeline": {
    "retrieval_ms": 14.52,
    "triage_ms": 1.28,
    "log_analysis_ms": 0.15,
    "storage_ms": 0.03,
    "total_ms": 5315.98,
    "retrieval_display": "14.52 ms",
    "triage_display": "1.28 ms",
    "log_analysis_display": "0.15 ms",
    "storage_display": "0.03 ms",
    "total_display": "5315.98 ms"
  },
  "historical_bugs": [
    {
      "project": "Eclipse",
      "bug_id": "eclipse-12345",
      "summary": "NullPointerException in user login authentication",
      "similarity": 89,
      "severity": "Major",
      "status": "RESOLVED",
      "resolution": "FIXED",
      "component": "Authentication",
      "matching_factors": {
        "exception_type": true,
        "stack_trace_similarity": 75,
        "keywords": 85,
        "component": "Authentication"
      }
    }
  ],
  "retrieval_metadata": {
    "query_time_ms": 14,
    "retrieved_count": 5,
    "embedding_model": "all-MiniLM-L6-v2"
  }
}
```

---

## 2. `POST /extract-document`

Standalone endpoint for parsing text and stack traces from uploaded document files without triggering the full bug analysis pipeline.

### Request

- **Content-Type**: `multipart/form-data`
- **Body**: `files` (One or more attached `.pdf`, `.docx`, `.txt`, `.log` files)

### Response (`200 OK`)

```json
{
  "status": "success",
  "files_processed": 1,
  "results": [
    {
      "original_filename": "server.log",
      "file_type": ".log",
      "size_bytes": 1024,
      "extracted_text": "2026-08-02 18:00:00 ERROR [auth] NullPointerException..."
    }
  ]
}
```

---

## 3. `GET /health`

Health check endpoint to verify backend service availability and vector database connectivity.

### Response (`200 OK`)

```json
{
  "status": "healthy",
  "timestamp": "2026-08-02T18:00:00Z",
  "vector_store": "ChromaDB",
  "embedding_model": "all-MiniLM-L6-v2",
  "active_agents": ["triage", "log_analysis", "duplicate_detection", "root_cause", "remediation"]
}
```

---

## 4. `GET /analytics`

Retrieves aggregated defect pattern analytics and processing metrics from the SQLite persistence layer (`analytics.db`). Used to populate the Analytics dashboard.

### Response (`200 OK`)

```json
{
  "total_submissions": 45,
  "unique_defects": 30,
  "potential_duplicates": 5,
  "confirmed_duplicates": 10,
  "severity_distribution": {
    "S1 - Blocker": 2,
    "S2 - Critical": 8,
    "S3 - Major": 20,
    "S4 - Minor": 10,
    "S5 - Trivial": 5
  },
  "priority_distribution": {
    "P1 - Highest": 5,
    "P2 - High": 15,
    "P3 - Medium": 15,
    "P4 - Low": 8,
    "P5 - Lowest": 2
  },
  "top_components": {
    "Authentication": 12,
    "Database": 8,
    "UI": 5
  },
  "avg_execution_times_ms": {
    "retrieval": 15.2,
    "triage": 1.5,
    "log_analysis": 0.8,
    "duplicate_detection": 0.5,
    "root_cause": 2100.5,
    "remediation": 2500.2
  }
}
```

---

## 5. `POST /knowledge-base/resolve`

Explicitly confirms the resolution of a previously submitted bug and queues it for ingestion into the ChromaDB historical knowledge base. **This is an explicit human/developer confirmation step and is NOT inferred by the AI.** 

### Request

- **Content-Type**: `application/json`

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `submission_id` | `string` | **Yes** | The unique ID returned from the initial `/submit-bug` analysis. |
| `resolved` | `boolean` | **Yes** | Must be `true`. Indicates developer confirmation that the bug is resolved. |
| `resolution_text` | `string` | **Yes** | The actual, final fix or strategy implemented by the developer. |

### Response: Accepted & Queued (`202 Accepted`)

If the bug passes all Quality Gate conditions (e.g., it is a Unique Defect, high confidence root cause, not already in the DB), it is queued for background ingestion using a deterministic ID (`KB-{submission_id}`).

```json
{
  "status": "accepted",
  "message": "Resolution confirmed. Ingestion task queued.",
  "knowledge_base_status": "queued",
  "submission_id": "dc20527d7dbf4c5bb5007b826a9bcae2"
}
```

### Response: Quality Gate Rejection (`400 Bad Request`)

If the submission fails the Quality Gate (e.g. it was a Confirmed Duplicate, or lacked a confirmed `resolved=true` state):

```json
{
  "detail": "Quality Gate Failed: Only 'Unique Defect' or 'Potential Duplicate' bugs can be ingested. This bug was a 'Confirmed Duplicate'."
}
```
