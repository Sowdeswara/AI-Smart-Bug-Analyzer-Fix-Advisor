# API Reference

The AI Bug Analyzer backend exposes RESTful API endpoints built on FastAPI.

---

## 1. `POST /submit-bug`

Submit a bug report with optional document attachments (PDF, DOCX, TXT, LOG). Executes the multi-agent analysis pipeline and returns structured triage, log analysis, RAG matches, execution timeline, and explainability metadata.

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
    "severity": "S2 – Critical",
    "priority": "P1 – Highest",
    "category": "Authentication",
    "confidence": 75,
    "reasoning": "Classified as S2 – Critical based on technical impact. Priority is P1 – Highest based on business urgency.",
    "root_cause": "Rule-based analysis identified root cause from log patterns.",
    "recommended_fix": [
      "Add defensive null-check validations before method invocation.",
      "Review input sanitization in the affected service component."
    ]
  },
  "agent_executions": {
    "triage": {
      "agent_name": "Triage Agent",
      "status": "completed",
      "execution_time_ms": 1.28,
      "inputs_received": {
        "title": "NullPointerException in UserService",
        "description": "User login fails intermittently during authentication validation.",
        "stack_trace": "...",
        "historical_bugs_count": 5
      },
      "decision_process": [
        "1. Evaluated technical impact indicators from submission (detected heuristic signal 'nullpointerexception').",
        "2. Evaluated business urgency factors and impact scope.",
        "3. Synthesized historical consensus from 5 RAG-retrieved bugs.",
        "4. Assigned official severity S2 – Critical and priority P1 – Highest with confidence score 75%."
      ],
      "evidence_used": [
        "Detected exception: NullPointerException (+30)",
        "Historical consensus: top-3 severities=['minor', 'blocker', 'normal'], weighted avg=1.74 (+8)"
      ],
      "warnings": [],
      "structured_output": {
        "severity": "S2 – Critical",
        "priority": "P1 – Highest",
        "affected_component": "Authentication",
        "confidence": 75,
        "reasoning": "Classified as S2 – Critical based on technical impact."
      }
    },
    "log_analysis": {
      "agent_name": "Log Analysis Agent",
      "status": "completed",
      "execution_time_ms": 0.15,
      "inputs_received": {
        "stack_trace_length": 245
      },
      "decision_process": [
        "1. Identified programming language: Java (detected via Java exception / stack frame patterns).",
        "2. Extracted root exception: java.lang.NullPointerException with message: Cannot invoke String.equals(Object).",
        "3. Parsed 3 stack frames from the trace.",
        "4. Isolated top-level failure point: UserService.validateUsername:45 in package com.example.auth.",
        "5. Extracted full vertical code execution path across all parsed stack frames."
      ],
      "evidence_used": [
        "Language: Java",
        "Exception: java.lang.NullPointerException",
        "Error Message: Cannot invoke String.equals(Object)",
        "Stack Frames: 3 extracted",
        "Failure Point: UserService.validateUsername:45",
        "Package: com.example.auth"
      ],
      "warnings": [],
      "structured_output": {
        "exception_type": "java.lang.NullPointerException",
        "error_message": "Cannot invoke String.equals(Object)",
        "failure_point": "UserService.validateUsername:45",
        "class_name": "UserService",
        "method_name": "validateUsername",
        "line_number": 45,
        "file_name": "UserService.java",
        "package": "com.example.auth",
        "framework": "Java Standard Library",
        "language": "Java",
        "code_path": [
          "com.example.auth.UserService.validateUsername(UserService.java:45)",
          "com.example.auth.UserService.login(UserService.java:20)"
        ]
      }
    }
  },
  "execution_timeline": {
    "retrieval_ms": 14.52,
    "triage_ms": 1.28,
    "log_analysis_ms": 0.15,
    "storage_ms": 0.03,
    "total_ms": 15.98
  },
  "historical_bugs": [
    {
      "project": "Eclipse",
      "bug_id": "eclipse-12345",
      "summary": "NullPointerException in user login authentication",
      "similarity": 89.4,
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
    "query_time_ms": 14.52,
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
  "active_agents": ["triage", "log_analysis"]
}
```
