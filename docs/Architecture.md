# System Architecture

The **AI Smart Bug Analyzer** is an intelligent defect analysis platform designed with a modular, extensible multi-agent architecture powered by Retrieval-Augmented Generation (RAG).

---

## 1. High-Level Architecture Overview

The system is structured across four primary layers:

```mermaid
graph TD
    User([User / Browser]) <--> ReactUI[React SaaS Frontend]
    ReactUI <--> FastAPI[FastAPI REST API Layer]
    
    subgraph Ingestion & Preprocessing
        Docs[Uploaded Documents PDF/DOCX/LOG/TXT] --> DocParsers[Document Processors]
        DocParsers --> TextCleaner[Text Cleaning & Normalization]
    end

    FastAPI --> DocParsers
    TextCleaner --> Orchestrator[Agent Orchestrator]

    subgraph RAG & Knowledge Retrieval
        ChromaDB[(ChromaDB Vector Store)]
        Embedder[SentenceTransformer all-MiniLM-L6-v2]
        RetrievalService[Retrieval Service]
        Embedder --> RetrievalService
        ChromaDB <--> RetrievalService
    end

    subgraph Multi-Agent Execution Engine
        Orchestrator --> RetrievalService
        RetrievalService --> Context[AnalysisContext]
        Orchestrator --> Triage[Triage Agent]
        Orchestrator --> LogAnalysis[Log Analysis Agent]
        Triage --> Context
        LogAnalysis --> Context
    end

    subgraph Storage & Persistence
        Context --> Storage[Storage Service]
        Storage --> ResponseGen[Response Generator]
    end

    ResponseGen --> FastAPI
```

---

## 2. Core Architectural Components

### A. Document Processing Subsystem (`backend/document_processors/`)
- **Factory Pattern**: `ParserFactory` dynamically selects the appropriate parser based on file MIME type and extension (`.pdf`, `.docx`, `.txt`, `.log`).
- **Parsers**:
  - `PDFParser`: Leverages `PyMuPDF` (`fitz`) for robust text and stack trace extraction from binary PDF reports.
  - `DOCXParser`: Uses `python-docx` to extract structured paragraphs and tables.
  - `TXTParser` / `LOGParser`: Handles plain UTF-8 text files and raw server log dumps.
- **Aggregation**: Extracted document texts are merged into an `effective_stack_trace` and `combined_text` to eliminate data loss.

### B. RAG & Vector Knowledge Base (`backend/data_pipeline/`, `backend/services/`)
- **Data Ingestion**: Processes historical bug reports from open-source repositories (Mozilla, Eclipse, GCC, WineHQ, FreeDesktop).
- **Chunking**: Uses LangChain Recursive Text Splitters with semantic chunking and metadata preservation.
- **Vector Storage**: ChromaDB collection storing normalized bug summaries, descriptions, components, and historical resolutions.
- **Embedding Model**: `all-MiniLM-L6-v2` generating 384-dimensional dense semantic vectors.
- **Single-Query Retrieval**: Orchestrator queries ChromaDB exactly once per submission and provides the top 5 matches into the `AnalysisContext`.

### C. Agent Orchestration Engine (`backend/orchestrator/`)
- **Single Flow Owner**: The `AgentOrchestrator` owns the sequential pipeline:
  1. Executes RAG Retrieval (high-resolution stage timing recorded).
  2. Populates `AnalysisContext`.
  3. Executes `TriageAgent` with failure isolation.
  4. Executes `LogAnalysisAgent` with failure isolation.
  5. Passes enriched context to `StorageService`.
  6. Constructs the unified, backward-compatible API response.
- **Isolation**: Agents never call each other directly; all shared state is maintained strictly through `AnalysisContext`.

### D. Multi-Agent System (`backend/agents/`)
- **Base Agent (`BaseAgent`)**: Abstract interface enforcing deterministic execution, structured outputs, high-resolution execution timing, decision process tracing, and evidence collection.
- **Triage Agent (`TriageAgent`)**:
  - Evaluates technical impact (Severity: `S1 – Blocker` to `S5 – Trivial / Low`).
  - Evaluates business urgency (Priority: `P1 – Highest` to `P5 – Lowest`).
  - Classifies component area and calculates confidence based on historical consensus and heuristic keywords.
  - Generates transparent step-by-step `decision_process` and `evidence_used` metrics.
- **Log Analysis Agent (`LogAnalysisAgent`)**:
  - Multi-language stack trace parsing (Java, Python, C++, generic logs).
  - Specialized Java SQL/JDBC exception handling (`SQLException`, `SQLTimeoutException`, `Communications link failure`).
  - Isolated failure point detection (`Class.method:line`) and vertical code path hierarchy reconstruction.
  - Generates explainability logs and evidence chips.

### E. Frontend Dashboard (`frontend/`)
- **React SaaS Application**: Modern, dark-mode inspired enterprise dashboard with clean typography and responsive layouts.
- **Execution Timeline**: Displays high-resolution sub-millisecond execution benchmarks for every pipeline stage.
- **Agent Explainability Cards**: Detailed inspection views for Triage and Log Analysis decisions, input metadata, evidence chips, and warning indicators.
- **Historical Matches**: Interactive cards with matching factor breakdown and detail modal dialogs.

---

## 3. Data Flow

```
1. User Submission (Form Text + Attachments)
       │
2. FastAPI Route Handler (/submit-bug)
       │
3. Document Processing (Extract text from PDF/DOCX/LOG/TXT)
       │
4. Input Aggregation (Build SubmissionData with effective_stack_trace)
       │
5. Agent Orchestrator Initialization
       │
6. Stage 1: RAG Retrieval (ChromaDB top-5 similarity search)
       │
7. AnalysisContext Assembly
       │
8. Stage 2: Triage Agent Execution (Severity S1-S5, Priority P1-P5)
       │
9. Stage 3: Log Analysis Agent Execution (Exception, Stack Frames, Failure Point)
       │
10. Stage 4: Storage Service Persistence
       │
11. Response Construction (Structured JSON with Explainability & Timeline)
       │
12. React Dashboard Render (Execution Timeline & Agent Cards)
```

---

## 4. Extensibility & Future Milestones

The pipeline is designed for plug-and-play expansion in Milestone 3 without architectural modifications:
- **Root Cause Agent**: Plugs into `AgentOrchestrator` after `LogAnalysisAgent` to synthesize deep diagnostic hypotheses.
- **Duplicate Detection Agent**: Utilizes cosine similarity scores from `retrieval_service` to flag candidate duplicates.
- **Remediation Agent**: Synthesizes verified bug fixes and code recommendations.
- **LLM Service Provider**: Pluggable provider adapter (e.g., Google Gemini / OpenAI) to power advanced reasoning prompts using the existing `AnalysisContext`.
