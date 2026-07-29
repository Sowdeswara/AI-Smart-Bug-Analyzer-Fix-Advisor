# API Reference

## `POST /submit-bug`

Accepts a bug submission and returns a structured AI Analysis along with the top retrieved historical bugs via RAG.

### Request Payload (FormData)
- `title` (string, required): The title of the bug.
- `description` (string, required): The description of the bug.
- `stack_trace` (string, optional): Relevant stack trace.
- `files` (List[File], optional): Attached logs or documents.

### Response Payload (JSON)

```json
{
  "status": "success",
  "bug_title": "NullPointerException when loading user profile",
  "bug_description": "The application crashes immediately with a NullPointerException when trying to access user.getProfile(). getName() returns null.",
  "stack_trace": "",
  "uploaded_files": [],
  "combined_text": "...",
  "processed_text": "...",
  "message": "Bug submission processed successfully.",
  "analysis": {
    "severity": "High",
    "category": "Runtime Exception",
    "root_cause": "The application attempts to access an object before it has been initialized or after it has been cleared.",
    "confidence": 85,
    "recommended_fix": [
      "Initialize the object before invoking methods.",
      "Add defensive null-check validations.",
      "Review the lifecycle of the affected component."
    ]
  },
  "historical_bugs": [
    {
      "project": "Eclipse",
      "bug_id": "eclipse-12345",
      "summary": "NullPointerException in user profile",
      "similarity": 89,
      "severity": "High",
      "status": "RESOLVED",
      "resolution": "FIXED",
      "component": "UI",
      "matching_factors": {
        "exception_type": true,
        "stack_trace_similarity": 0,
        "keywords": 85,
        "component": "UI"
      }
    }
  ],
  "retrieval_metadata": {
    "query_time_ms": 142,
    "retrieved_count": 5,
    "embedding_model": "all-MiniLM-L6-v2"
  }
}
```

## `POST /extract-document`
(Internal endpoint for parsing attached files).
