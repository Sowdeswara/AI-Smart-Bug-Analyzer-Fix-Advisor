# AI Smart Bug Analyzer & Fix Advisor

[![CI](https://github.com/your-org/ai-bug-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/ai-bug-analyzer/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange.svg)](https://www.trychroma.com/)

A rule-based multi-agent software defect triage and log analysis platform powered by **Retrieval-Augmented Generation (RAG)** and **ChromaDB**.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Milestone 2 Features](#milestone-2-features)
- [System Architecture](#system-architecture)
- [Multi-Agent Workflow](#multi-agent-workflow)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation & Setup](#installation--setup)
- [Running the Application](#running-the-application)
- [Running Automated Tests](#running-automated-tests)
- [API Reference](#api-reference)
- [User Interface](#user-interface)
- [Current Capabilities](#current-capabilities)
- [Current Limitations](#current-limitations)
- [Future Roadmap (Milestone 3+)](#future-roadmap-milestone-3)

---

## Project Overview

The **AI Smart Bug Analyzer** is a multi-agent platform engineered to streamline software defect management. When a defect report or error dump is submitted, the platform extracts text and stack traces from multi-format attachments (PDF, DOCX, TXT, LOG), queries a ChromaDB vector knowledge base containing historical bug resolutions, and coordinates specialized, decoupled rule-based agents to perform automated severity triage, urgency prioritization, failure point isolation, and explainable root-cause diagnosis.

---

## Problem Statement

Modern software engineering teams face significant challenges in defect management:
1. **High Triage Overhead**: Manually reading bug reports, classifying severity/priority, and routing to components consumes substantial engineering time.
2. **Repetitive Failures**: Similar bugs and recurring exceptions are frequently solved across projects without leveraging historical institutional knowledge.
3. **Complex Log Parsing**: Multi-framework stack traces (Java, Python, C++, SQL/JDBC) require deep expertise to extract the actual root failure point and execution call path.
4. **Lack of Explainability**: Automated tools often produce opaque predictions without transparent reasoning, evidence indicators, or execution benchmarks.

The **AI Smart Bug Analyzer** solves these problems by providing an automated, deterministic, and fully explainable multi-agent triage and log analysis pipeline backed by semantic vector search.

---

## Milestone 2 Features

The current release (Milestone 2) includes:

- **Bug Submission Module**: Unified intake supporting bug title, description, pasted stack traces, and document attachments.
- **Document Upload Support**: Extraction of defect details and crash logs from `.pdf`, `.docx`, `.txt`, and `.log` files.
- **Multi-Format Document Parsing**: PyMuPDF (`fitz`) binary PDF parser, `python-docx` parser, and robust UTF-8 text/log parsers.
- **Retrieval-Augmented Generation (RAG)**: Single-query semantic search querying a ChromaDB vector database of historical bug reports using `all-MiniLM-L6-v2`.
- **Historical Similar Bug Retrieval**: Surfaces the top 5 most relevant past bug reports along with matching factors (exception match, keyword overlap, stack trace similarity).
- **Agent Orchestrator**: Single execution coordinator enforcing failure isolation, sequential execution, and shared context management.
- **Unified Analysis Context**: Decoupled state container (`AnalysisContext`) passed through the pipeline to eliminate circular dependencies.
- **Triage Agent**:
  - Deterministic evaluation of technical impact (Official Severity: `S1 – Blocker` to `S5 – Trivial / Low`).
  - Deterministic evaluation of business urgency (Official Priority: `P1 – Highest` to `P5 – Lowest`).
  - Heuristic signal detection and historical consensus synthesis.
- **Log Analysis Agent**:
  - Automatic language detection (Java, Python, C++, generic logs).
  - Deep Java SQL / JDBC exception parsing (`SQLException`, `SQLTimeoutException`, `Communications link failure`).
  - Isolated failure point detection (`Class.method:line`) and vertical code path hierarchy reconstruction.
- **Agent Explainability System**: Step-by-step decision traces (`decision_process`) and semantic evidence chips (`evidence_used`) for all active agents.
- **Execution Timeline**: High-resolution sub-millisecond stage benchmarking across Retrieval, Triage, Log Analysis, and Storage.
- **End-to-End REST API**: FastAPI backend providing `/submit-bug`, `/extract-document`, and `/health`.
- **Enterprise React Dashboard**: Clean, responsive frontend displaying the execution timeline, agent explainability cards, structured outputs, and historical similarity modals.

---

## System Architecture

```mermaid
graph TD
    subgraph Client Layer
        Browser([User Browser])
        Dashboard[React Dashboard]
        Browser <--> Dashboard
    end

    subgraph API & Ingestion Layer
        FastAPI[FastAPI REST API /submit-bug]
        DocFactory[Parser Factory]
        PDFParser[PDF Parser PyMuPDF]
        DOCXParser[DOCX Parser python-docx]
        LogParser[TXT / LOG Parser]
        Cleaner[Text Cleaner & Normalizer]

        Dashboard <--> FastAPI
        FastAPI --> DocFactory
        DocFactory --> PDFParser & DOCXParser & LogParser
        PDFParser & DOCXParser & LogParser --> Cleaner
    end

    subgraph Orchestration & Context
        Orchestrator[Agent Orchestrator]
        Context[(Analysis Context)]
        Cleaner --> Orchestrator
        Orchestrator <--> Context
    end

    subgraph RAG & Knowledge Layer
        Chroma[(ChromaDB Vector Store)]
        Embedder[SentenceTransformer all-MiniLM-L6-v2]
        Retrieval[Retrieval Service]

        Embedder --> Retrieval
        Retrieval <--> Chroma
        Orchestrator --> Retrieval
        Retrieval --> Context
    end

    subgraph Specialized Agents
        Triage[Triage Agent Severity S1-S5, Priority P1-P5]
        LogAnalysis[Log Analysis Agent Stack Trace & Code Path]

        Orchestrator --> Triage
        Triage --> Context
        Orchestrator --> LogAnalysis
        LogAnalysis --> Context
    end

    subgraph Response Generation
        Storage[Storage Service]
        ResponseGen[Unified Response Builder]

        Context --> Storage
        Storage --> ResponseGen
        ResponseGen --> FastAPI
    end
```

---

## Multi-Agent Workflow

```
1. User Submission
   └─ Submits Title, Description, Stack Trace, and/or Attachments via React UI.
2. Ingestion & Document Processing
   └─ Extracted document texts are merged into an effective_stack_trace.
3. RAG Retrieval Stage (Stage 1)
   └─ Generates dense embedding (384-dim) and queries ChromaDB for top-5 historical bugs.
4. Triage Agent Execution (Stage 2)
   └─ Evaluates technical impact (S1–S5) and business urgency (P1–P5).
   └─ Records transparent decision trace and evidence indicators.
5. Log Analysis Agent Execution (Stage 3)
   └─ Detects language, extracts root exception, parses frames, and isolates failure point.
   └─ Reconstructs full vertical call hierarchy.
6. Storage & Response Assembly (Stage 4)
   └─ High-resolution timing recorded across all stages.
   └─ Constructs unified, backward-compatible API response.
7. Dashboard Visualization
   └─ Renders Execution Timeline, Agent Explainability cards, and RAG Matches.
```

---

## Technology Stack

| Domain | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Backend Framework** | [FastAPI](https://fastapi.tiangolo.com/) | `0.115.0` | High-performance async REST API |
| **ASGI Server** | [Uvicorn](https://www.uvicorn.org/) | `0.30.6` | Production-ready ASGI server |
| **Data Validation** | [Pydantic](https://docs.pydantic.dev/) | `2.9.2` | Request/response schemas and settings |
| **Vector Database** | [ChromaDB](https://www.trychroma.com/) | `0.5.5` | Dense vector similarity search |
| **Embeddings** | [Sentence-Transformers](https://www.sbert.net/) | `3.0.1` | `all-MiniLM-L6-v2` dense embedding model |
| **Text Chunking** | [LangChain Text Splitters](https://python.langchain.com/) | `0.2.4` | Recursive semantic document chunking |
| **PDF Extraction** | [PyMuPDF](https://pymupdf.readthedocs.io/) | `1.24.10` | Binary PDF text and stack trace extraction |
| **DOCX Extraction** | [python-docx](https://python-docx.readthedocs.io/) | `1.1.2` | Microsoft Word document text extraction |
| **Frontend Framework** | [React](https://react.dev/) | `18.3.1` | Dynamic single-page user interface |
| **Routing** | [React Router](https://reactrouter.com/) | `6.26.2` | Client-side routing and navigation |
| **HTTP Client** | [Axios](https://axios-http.com/) | `1.7.7` | Frontend-to-backend API communication |

---

## Project Structure

```
ai-bug-analyzer/
├── .github/
│   └── workflows/
│       └── ci.yml                     # Continuous Integration workflow
├── docs/
│   ├── Architecture.md                # In-depth architectural specification
│   └── API_REFERENCE.md               # Complete REST API reference
├── backend/
│   ├── main.py                        # FastAPI application entry point
│   ├── config.py                      # Environment configuration & settings
│   ├── requirements.txt               # Backend Python dependencies
│   ├── run_pipeline.py                # ChromaDB ingestion CLI script
│   ├── test_retrieval.py              # Semantic retrieval verification tool
│   ├── agents/                        # Multi-agent analysis implementations
│   │   ├── base_agent.py              # Abstract agent base class
│   │   ├── triage_agent.py            # S1-S5 Severity & P1-P5 Priority Triage Agent
│   │   └── log_analysis_agent.py      # Multi-language stack trace Log Analysis Agent
│   ├── api/                           # FastAPI route handlers
│   │   ├── bug_submission.py          # /submit-bug orchestration endpoint
│   │   ├── document_extraction.py     # /extract-document standalone endpoint
│   │   └── health.py                  # /health check endpoint
│   ├── data/                          # Dataset management & download scripts
│   │   ├── README.md                  # Dataset instructions
│   │   └── download_datasets.py       # Kaggle dataset acquisition helper
│   ├── data_pipeline/                 # Data preprocessing, chunking, and embedding
│   │   ├── chunker.py                 # Recursive text chunking
│   │   ├── embedder.py                # SentenceTransformer embedding manager
│   │   ├── merge_datasets.py          # Dataset deduplication & normalization
│   │   ├── pipeline.py                # Ingestion batch coordinator
│   │   ├── preprocessor.py            # Raw bug report cleaner
│   │   └── dataset_adapters/          # Per-project dataset schema adapters
│   ├── document_processors/           # Document parsing subsystem
│   │   ├── base_parser.py             # Abstract document parser
│   │   ├── parser_factory.py          # Dynamic MIME/extension factory
│   │   ├── pdf_parser.py              # PyMuPDF binary PDF parser
│   │   ├── docx_parser.py             # python-docx Word parser
│   │   ├── log_parser.py              # Server log dump parser
│   │   └── txt_parser.py              # Plaintext parser
│   ├── models/                        # Pydantic schemas & internal models
│   │   ├── agent_outputs.py           # Structured agent output schemas
│   │   ├── analysis_context.py        # Shared AnalysisContext container
│   │   └── schemas.py                 # API request & response models
│   ├── orchestrator/                  # Pipeline execution coordinator
│   │   └── agent_orchestrator.py      # AgentOrchestrator implementation
│   ├── preprocessing/                 # Text normalization utilities
│   │   └── text_cleaner.py            # Sanitization and regex cleaner
│   ├── services/                      # Core business services
│   │   ├── matching_service.py        # Historical bug matching factor calculator
│   │   ├── retrieval_service.py       # ChromaDB RAG retrieval service
│   │   ├── storage_service.py         # Persistence coordinator
│   │   └── llm_service.py             # LLM provider interface placeholder (M3)
│   ├── tests/                         # Automated test suite
│   │   ├── test_agent_orchestrator.py # Orchestrator unit tests
│   │   ├── test_triage_agent.py       # Triage Agent unit tests
│   │   ├── test_log_analysis_agent.py # Log Analysis Agent unit tests
│   │   ├── test_pdf_stack_trace_flow.py # Multi-input flow tests (4 scenarios)
│   │   └── test_api_submit_bug.py     # End-to-end API integration tests
│   ├── uploads/                       # Temporary uploaded file directory
│   └── utils/                         # Logging and file helpers
│       ├── file_utils.py              # File validation & disk storage
│       └── logger.py                  # Formatted standard logging
├── frontend/
│   ├── package.json                   # React dependencies and scripts
│   ├── src/
│   │   ├── App.js                     # Root router component
│   │   ├── App.css                    # Unified enterprise design system
│   │   ├── index.js                   # React DOM entry point
│   │   ├── api/
│   │   │   └── bugApi.js              # Axios API client
│   │   └── pages/
│   │       ├── Home.js                # Landing page
│   │       ├── BugSubmission.js       # Bug intake form with attachments
│   │       └── SubmissionResult.js    # Multi-agent dashboard & timeline
│   └── public/
│       └── index.html                 # HTML template
├── README.md                          # Project documentation
└── TESTING.md                         # Testing & verification guide
```

---

## Installation & Setup

### Prerequisites
- **Python**: `3.11+`
- **Node.js**: `18.x+` (with `npm`)
- **Git**: `2.x+`

### 1. Clone the Repository
```bash
git clone https://github.com/your-org/ai-bug-analyzer.git
cd ai-bug-analyzer
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 3. Frontend Setup
```bash
cd ../frontend
npm install
```

### 4. Populate Knowledge Base (Optional / Recommended)
To populate ChromaDB with historical bug reports from Kaggle/Zenodo:
```bash
cd ../backend
python data/download_datasets.py
python run_pipeline.py --generic data/kaggle/*.csv
```

---

## Running the Application

### Start Backend API Server
```bash
cd backend
python main.py
```
- API will be live at: `http://127.0.0.1:8000`
- Interactive OpenAPI Swagger Docs: `http://127.0.0.1:8000/docs`

### Start Frontend Dashboard
```bash
cd frontend
npm start
```
- Web Application will open at: `http://localhost:3000`

---

## Running Automated Tests

Run the complete test suite from the `backend/` directory:

```bash
cd backend

# 1. Test Agent Orchestration & Failure Isolation
python tests/test_agent_orchestrator.py

# 2. Test Triage Agent (Severity S1-S5 & Priority P1-P5)
python tests/test_triage_agent.py

# 3. Test Log Analysis Agent (Java SQL, Python, C++, Call Paths)
python tests/test_log_analysis_agent.py

# 4. Test Multi-Input Stack Trace Ingestion (PDF, LOG, Text, Merged)
python tests/test_pdf_stack_trace_flow.py

# 5. Test End-to-End API Integration
python tests/test_api_submit_bug.py
```

---

## API Reference

### Primary Endpoint: `POST /submit-bug`
Accepts `multipart/form-data` with bug details and optional attachments.

```bash
curl -X POST http://127.0.0.1:8000/submit-bug \
  -F "title=NullPointerException in UserService" \
  -F "description=Application fails during user login authentication." \
  -F "stack_trace=java.lang.NullPointerException at com.example.auth.UserService.login(UserService.java:45)" \
  -F "files=@crash_log.pdf"
```

For complete schemas and responses, see [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md).

---

## User Interface

```
+-----------------------------------------------------------------------------+
|                            AI BUG ANALYZER                                  |
+-----------------------------------------------------------------------------+
|                                                                             |
|  [ SUBMITTED BUG ]                                                          |
|  Title: NullPointerException in UserService                                 |
|  Description: User login fails during authentication validation.            |
|  Attached Files: crash_dump.pdf (947 bytes)                                 |
|                                                                             |
|  [ AGENT EXECUTION TIMELINE ]                                               |
|  Retrieval: 14.52 ms  |  Triage: 1.28 ms  |  Log Analysis: 0.15 ms  |  Total: 15.98 ms |
|                                                                             |
|  +-------------------------------+  +------------------------------------+  |
|  | TRIAGE AGENT                  |  | LOG ANALYSIS AGENT                 |  |
|  | Severity: S2 - Critical       |  | Language: Java                     |  |
|  | Priority: P1 - Highest        |  | Exception: NullPointerException    |  |
|  | Confidence: 75%               |  | Failure Point: UserService.java:45 |  |
|  | Decision Process (4 steps)    |  | Decision Process (5 steps)         |  |
|  | Evidence Used (2 chips)       |  | Evidence Used (6 chips)            |  |
|  +-------------------------------+  +------------------------------------+  |
|                                                                             |
|  [ HISTORICAL SIMILAR BUGS (RAG) ]                                          |
|  * Eclipse-12345: NPE in auth validation (89.4% Match)                     |
|  * Mozilla-67890: Null check omitted in login flow (82.1% Match)           |
|                                                                             |
+-----------------------------------------------------------------------------+
```

---

## Current Capabilities

- **Deterministic Rule-Based Intelligence**: Immediate, sub-millisecond triage and log analysis with zero external API costs.
- **Robust Document Ingestion**: Accurately extracts text and stack traces from PDFs, Word documents, server logs, and raw text.
- **Explainable Multi-Agent Output**: Every classification is supported by an audit trail showing the reasoning steps and extracted evidence.
- **Deep Stack Trace Call Hierarchy**: Reconstructs execution frames from top-level exceptions down to underlying root causes.
- **Sub-Millisecond Execution Benchmarks**: Real-time performance metrics tracking every phase of the pipeline.

---

## Current Limitations

- **Rule-Based Reasoning**: Triage and log analysis are currently driven by deterministic rule engines and heuristic patterns. LLM-based generative reasoning is scheduled for Milestone 3.
- **Language Stack Coverage**: Specialized parsers are currently optimized for Java (including SQL/JDBC), Python, and C++. Other languages fall back to generic log extractors.
- **Single-Node Vector Store**: ChromaDB operates in local embedded mode suitable for single-node deployments.

---

## Future Roadmap (Milestone 3+)

- [ ] **LLM Provider Integration**: Connect pluggable LLM backends (Google Gemini, OpenAI) to generate generative diagnostic summaries.
- [ ] **Root Cause Agent**: Synthesize deep semantic root-cause hypotheses using historical RAG bug context as prompt context.
- [ ] **Duplicate Detection Agent**: Automatic candidate duplicate detection with cross-project similarity thresholds.
- [ ] **Remediation Agent**: Automated patch generation and recommended code-level fixes.
- [ ] **Distributed Vector Database**: Support for cloud-native vector backends (Qdrant / Milvus / Pinecone).
