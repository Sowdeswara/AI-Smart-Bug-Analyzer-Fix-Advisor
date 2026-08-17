# AI Smart Bug Analyzer & Fix Advisor

[![CI](https://github.com/your-org/ai-bug-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/ai-bug-analyzer/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange.svg)](https://www.trychroma.com/)

A multi-agent software defect triage, log analysis, and remediation platform powered by **Retrieval-Augmented Generation (RAG)**, **ChromaDB**, and **Large Language Models (LLMs)**.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Milestone 3 Features (Current)](#milestone-3-features-current)
- [System Architecture](#system-architecture)
- [Multi-Agent Workflow](#multi-agent-workflow)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation & Setup](#installation--setup)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Running Automated Tests](#running-automated-tests)
- [API Reference](#api-reference)
- [User Interface](#user-interface)
- [Project Milestones](#project-milestones)

---

## Project Overview

The **AI Smart Bug Analyzer** is a multi-agent platform engineered to streamline software defect management. When a defect report or error dump is submitted, the platform extracts text and stack traces from multi-format attachments (PDF, DOCX, TXT, LOG), queries a ChromaDB vector knowledge base containing historical bug resolutions, and coordinates specialized, decoupled agents to perform automated severity triage, duplicate detection, failure point isolation, explainable root-cause diagnosis, and actionable code remediation.

---

## Problem Statement

Modern software engineering teams face significant challenges in defect management:
1. **High Triage Overhead**: Manually reading bug reports, classifying severity/priority, and routing to components consumes substantial engineering time.
2. **Repetitive Failures**: Similar bugs and recurring exceptions are frequently solved across projects without leveraging historical institutional knowledge.
3. **Complex Log Parsing**: Multi-framework stack traces (Java, Python, C++, SQL/JDBC) require deep expertise to extract the actual root failure point and execution call path.
4. **Lack of Explainability & Fix Actionability**: Automated tools often produce opaque predictions without transparent reasoning, evidence indicators, or actionable remediation code.

The **AI Smart Bug Analyzer** solves these problems by providing an automated, explainable multi-agent pipeline backed by semantic vector search and generative LLM intelligence.

---

## Milestone 3 Features (Current)

The current release (Milestone 3 - COMPLETED) includes:

- **Bug Submission Module**: Unified intake supporting bug title, description, pasted stack traces, and document attachments (`.pdf`, `.docx`, `.txt`, `.log`).
- **Retrieval-Augmented Generation (RAG)**: Single-query semantic search querying a ChromaDB vector database of historical bug reports using `all-MiniLM-L6-v2`.
- **Agent Orchestrator**: Single execution coordinator enforcing failure isolation, sequential execution, and shared context management.
- **Triage Agent (Deterministic)**: Evaluates technical impact (Severity `S1-S5`) and business urgency (Priority `P1-P5`) based on historical consensus.
- **Log Analysis Agent (Deterministic)**: Multi-language stack trace parsing (Java, Python, C++) with failure point isolation and vertical code path hierarchy reconstruction.
- **Duplicate Detection Agent (Deterministic)**: Multi-factor semantic similarity duplicate detection avoiding redundant LLM/RAG calls. It classifies issues into `Confirmed Duplicate`, `Potential Duplicate`, or `Unique Defect` with strict `bug_id` deduplication.
- **Root Cause Agent (LLM-Powered)**: Synthesizes a deep root-cause hypothesis, category, and indicators using Gemini (or other LLMs), with a seamless deterministic fallback engine if the LLM is unavailable.
- **Remediation Agent (LLM-Powered)**: Generates actionable patch strategies, proposed code fixes, and verification plans using generative LLMs, with deterministic mappings as a fallback.
- **Execution Timeline**: High-resolution sub-millisecond stage benchmarking tracking `Deterministic` vs `LLM` execution modes.
- **Enterprise React Dashboard**: Clean frontend displaying the timeline, multi-column agent explainability cards, structured key outputs, interactive decision process modals, and historical bug matching cards.

---

## System Architecture

The backend utilizes an event-driven, pipeline-oriented architecture consisting of Document Parsing, RAG Retrieval, Deterministic Agents, LLM-powered Agents, and unified API Generation. 

For full details, see the [Architecture Documentation](docs/Architecture.md).

---

## Multi-Agent Workflow

```
1. User Submission
   └─ Submits Title, Description, Stack Trace, and/or Attachments via React UI.
2. Ingestion & Document Processing
   └─ Extracted document texts are merged into an effective_stack_trace.
3. RAG Retrieval Stage
   └─ Generates dense embedding and queries ChromaDB exactly once.
4. Triage Agent Execution (Deterministic)
   └─ Evaluates technical impact (S1–S5) and business urgency (P1–P5).
5. Log Analysis Agent Execution (Deterministic)
   └─ Detects language, extracts root exception, parses frames, isolates failure point.
6. Duplicate Detection Agent Execution (Deterministic)
   └─ Evaluates retrieval context to flag semantic duplicates and calculates composite scores.
7. Root Cause Agent Execution (LLM / Fallback)
   └─ Generates hypothesis and categories.
8. Remediation Agent Execution (LLM / Fallback)
   └─ Generates fixes, risks, and verification steps.
9. Storage & Response Assembly
   └─ Constructs unified REST response and high-resolution timing.
10. Dashboard Visualization
   └─ Renders Execution Timeline, Agent Cards, Structured Outputs, and Historical Matches.
```

---

## Technology Stack

| Domain | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | FastAPI (`0.115.0`) | High-performance async REST API |
| **Vector Database** | ChromaDB (`0.5.5`) | Dense vector similarity search |
| **Embeddings** | Sentence-Transformers | `all-MiniLM-L6-v2` dense embedding model |
| **LLM Provider** | Google GenAI SDK | Gemini models (1.5 Flash/Pro) integration |
| **PDF/DOCX Extractor** | PyMuPDF / python-docx | Binary document text extraction |
| **Frontend Framework** | React (`18.3.1`) | Dynamic single-page user interface |

---

## Project Structure

```
ai-bug-analyzer/
├── docs/
│   ├── Architecture.md                # In-depth architectural specification
│   └── API_REFERENCE.md               # Complete REST API reference
├── backend/
│   ├── main.py                        # FastAPI application entry point
│   ├── config.py                      # Environment configuration
│   ├── agents/                        # Multi-agent analysis implementations
│   │   ├── triage_agent.py            # S1-S5 Severity & P1-P5 Priority
│   │   ├── log_analysis_agent.py      # Stack trace extraction
│   │   ├── duplicate_detection_agent.py # Deterministic multi-factor duplication
│   │   ├── root_cause_agent.py        # LLM Root Cause hypothesis
│   │   └── remediation_agent.py       # LLM Fix generation
│   ├── api/                           # FastAPI route handlers
│   ├── data_pipeline/                 # ChromaDB preprocessors and chunkers
│   ├── document_processors/           # PDF/DOCX/TXT/LOG parsing subsystem
│   ├── models/                        # Pydantic schemas (AgentOutputs, AnalysisContext)
│   ├── orchestrator/                  # AgentOrchestrator pipeline coordinator
│   ├── services/                      # RAG retrieval, Storage, and LLM services
│   └── tests/                         # Automated test suite (pytest)
├── frontend/
│   ├── package.json                   # React dependencies and scripts
│   ├── src/
│   │   ├── App.css                    # Unified enterprise design system
│   │   └── pages/                     # BugSubmission and SubmissionResult (Dashboard)
├── README.md                          # Project documentation
└── TESTING.md                         # Testing & verification guide
```

---

## Installation & Setup

### Prerequisites
- **Python**: `3.11+`
- **Node.js**: `18.x+` (with `npm`)

### 1. Clone the Repository
```bash
git clone https://github.com/your-org/ai-bug-analyzer.git
cd ai-bug-analyzer
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 3. Frontend Setup
```bash
cd ../frontend
npm install
```

---

## Environment Configuration

Configure the `backend/.env` file to select the LLM provider for the Root Cause and Remediation agents:

```env
# backend/.env
LLM_PROVIDER=gemini # Valid options: gemini, openai, auto
LLM_MODEL=gemini-1.5-flash
GEMINI_API_KEY=your_secure_api_key_here
LLM_TEMPERATURE=0.2
```

*Note: If no API key is provided, or if the LLM service is down, the backend will automatically gracefully fallback to the deterministic reasoning engine.*

**Security Warning**: Never commit your `.env` file or hardcode API keys in source code.

---

## Running the Application

### Start Backend API Server
```bash
cd backend
python main.py
```
- API live at: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### Start Frontend Dashboard
```bash
cd frontend
npm start
```
- Web Application opens at: `http://localhost:3000`

---

## Running Automated Tests

Run the complete test suite from the `backend/` directory:

```bash
cd backend
python -m pytest tests -v
```

For manual end-to-end verification and testing scenarios, see [`TESTING.md`](TESTING.md).

---

## API Reference

The primary endpoint is `POST /submit-bug`, which accepts multipart form data (text and files) and returns a comprehensive structured JSON response containing the timeline, RAG metadata, and all agent outputs.

For detailed request/response payloads, see [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md).

---

## User Interface

The React frontend presents a unified dashboard consisting of:
- **Execution Timeline**: High-resolution latency profiling highlighting `LLM` vs `Deterministic` processing blocks.
- **Agent Explainability Cards**: Side-by-side Input, Evidence, and Key Structured Output inspection for all 5 specialized agents.
- **Decision Process Viewer**: Interactive modal containing the step-by-step reasoning logs.
- **Historical Bugs Modal**: Interactive breakdown of semantic vector similarity and composite duplicate metrics.

---

## Project Milestones

- **Milestone 1**: COMPLETED (Core ingestion, basic Triage & Log Analysis agents)
- **Milestone 2**: COMPLETED (RAG Integration, ChromaDB, Context Sharing)
- **Milestone 3**: **COMPLETED** (LLM Root Cause & Remediation, Deterministic Duplicate Detection, UI Dashboards)
- **Milestone 4**: NOT STARTED (Defect Pattern Analytics, Knowledge Base Growth, Multi-dataset Testing)
