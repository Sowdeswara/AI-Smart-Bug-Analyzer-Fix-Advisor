# AI Smart Bug Analyzer & Fix Advisor

**Infosys Springboard Virtual Internship 7.0 — Artificial Intelligence Domain**

## Project Overview

This project is the **foundation phase** of an intelligent software defect
analysis platform. In this phase, the system accepts bug reports, extracts
text from supporting documents (PDF, DOCX, TXT, LOG), cleans and preprocesses
that text, and returns structured JSON output — laying the groundwork for
future AI-driven analysis (bug triage, duplicate detection, root cause
analysis, and remediation suggestions using RAG, AI agents, and a vector
database).

**This phase does NOT implement any AI analysis, agents, embeddings, or
vector search.** It is a clean, modular intake and preprocessing pipeline.

## Tech Stack

| Layer     | Technology                                      |
|-----------|--------------------------------------------------|
| Frontend  | React (JavaScript), React Router, Axios, plain CSS |
| Backend   | Python 3.11, FastAPI, Uvicorn, Pydantic v2       |
| Parsing   | PyMuPDF (PDF), python-docx (DOCX), stdlib (TXT/LOG) |

## Project Structure

```
ai-bug-analyzer/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Environment-based settings
│   ├── api/                     # Route handlers (health, bug_submission, document_extraction)
│   ├── models/                  # Pydantic request/response schemas
│   ├── document_processors/     # PDF/DOCX/TXT/LOG parsers + factory
│   ├── preprocessing/           # Text cleaning & combining utilities
│   ├── utils/                   # Logging, file validation helpers
│   └── uploads/                 # Uploaded files saved here
├── frontend/
│   └── src/
│       ├── api/bugApi.js        # Axios client
│       └── pages/               # Home, BugSubmission, SubmissionResult
└── docs/
```

## Getting Started

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # optional, defaults work out of the box
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`, with interactive docs
at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm start
```

The app will open at `http://localhost:3000`.

## API Endpoints

| Method | Endpoint            | Description                                      |
|--------|----------------------|---------------------------------------------------|
| GET    | `/health`            | Returns application status and metadata            |
| POST   | `/submit-bug`        | Submits a bug report + optional files, returns structured JSON |
| POST   | `/extract-document`  | Extracts text from one or more documents (standalone) |

### Example: `POST /submit-bug` response

```json
{
  "status": "success",
  "bug_title": "App crashes on login",
  "bug_description": "...",
  "stack_trace": "...",
  "uploaded_files": [
    {
      "original_filename": "crash_log.txt",
      "saved_filename": "3f2a9c1b-crash_log.txt",
      "file_type": ".txt",
      "size_bytes": 512,
      "extracted_text_preview": "..."
    }
  ],
  "combined_text": "...",
  "processed_text": "...",
  "message": "Bug submission processed successfully."
}
```

## Roadmap (Future Milestones — Not Implemented Yet)

- Triage Agent
- Log Analysis Agent
- Duplicate Detection Agent (via vector similarity search)
- Root Cause Analysis Agent
- Remediation / Fix Advisor Agent
- Multi-agent orchestration (LangChain)
- ChromaDB vector database + embeddings
- Retrieval-Augmented Generation (RAG) pipeline
