# System Architecture

The **AI Smart Bug Analyzer** is an intelligent defect analysis platform designed with a modular, extensible multi-agent architecture powered by Retrieval-Augmented Generation (RAG) and Large Language Models (LLMs).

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
        Orchestrator --> DuplicateDetection[Duplicate Detection Agent]
        Triage --> Context
        LogAnalysis --> Context
        DuplicateDetection --> Context
        
        Context --> RootCause[Root Cause Agent]
        RootCause --> Context
        Context --> Remediation[Remediation Agent]
        Remediation --> Context
    end

    subgraph Storage & Persistence
        Context --> Storage[Storage Service]
        Storage --> SQLite[(SQLite analytics.db)]
        Storage --> ResponseGen[Response Generator]
    end

    ResponseGen --> FastAPI

    subgraph Knowledge Base Growth (Out-of-Band)
        Developer([Developer]) --> ResolveAPI[POST /knowledge-base/resolve]
        ResolveAPI --> QualityGate[Knowledge Service Quality Gate]
        QualityGate --> ChromaDB
    end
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
- **Data Ingestion**: Processes historical bug reports.
- **Chunking**: Uses LangChain Recursive Text Splitters with semantic chunking and metadata preservation.
- **Vector Storage**: ChromaDB collection storing normalized bug summaries, descriptions, components, and historical resolutions.
- **Embedding Model**: `all-MiniLM-L6-v2` generating 384-dimensional dense semantic vectors.
- **Single-Query Retrieval**: Orchestrator queries ChromaDB exactly once per submission via `RetrievalService` and injects the top matches into the shared `AnalysisContext`. Subsequent agents consume these historical matches without performing additional DB queries.

### C. Agent Orchestration Engine (`backend/orchestrator/`)
- **Single Flow Owner**: The `AgentOrchestrator` strictly enforces the following sequential pipeline:
  1. Bug Submission (Ingest)
  2. Retrieval (RAG)
  3. Triage Agent Execution
  4. Log Analysis Agent Execution
  5. Duplicate Detection Agent Execution
  6. Root Cause Agent Execution
  7. Remediation Agent Execution
  8. Storage & Response Assembly
- **Isolation**: Agents never call each other directly; all shared state is maintained strictly through the `AnalysisContext`.

### D. Multi-Agent System (`backend/agents/`)

**Deterministic Agents:**
- **Triage Agent**: Evaluates technical impact (Severity `S1-S5`), business urgency (Priority `P1-P5`), and component classification using heuristics and historical consensus.
- **Log Analysis Agent**: Detects language (Java, Python, C++), isolates failure points (`Class.method:line`), and extracts the vertical code execution path.
- **Duplicate Detection Agent**:
  - Purely deterministic; NO LLM calls and NO extra RAG queries.
  - Deduplicates historical candidates by stable `bug_id`.
  - Calculates a composite multi-factor score distinct from normalized vector similarity.
  - **Classification Rules**:
    - No historical matches -> Unique Defect
    - Vector similarity >= 88% -> Confirmed Duplicate
    - Composite score >= 80% with supporting factor -> Confirmed Duplicate
    - Composite score >= 60% -> Potential Duplicate
    - Otherwise -> Unique Defect

**LLM-Powered Agents:**
- **Root Cause Agent**:
  - LLM-first reasoning utilizing Gemini (or configured provider).
  - Produces a root-cause hypothesis, category, confidence, indicators, contributing factors, and extracted evidence.
  - Gracefully falls back to a deterministic causal engine if the LLM is unavailable or fails.
- **Remediation Agent**:
  - LLM-first reasoning to synthesize a remediation strategy, proposed fix instructions, verification plan, potential risks, and confidence.
  - Gracefully falls back to a deterministic strategy mapping if the LLM is unavailable.

### E. Frontend Dashboard (`frontend/`)
- **React Application**: Clean, responsive enterprise UI rendering structured findings.
- **Agent Cards**: Displays Inputs, Evidence Used, and Key Structured Outputs (severity, priority, root cause, remediation fix, verification plan).
- **Interactive Modals**: Clickable "View Decision Process →" for agent execution trails and "View Details & Matching Factors →" for historical bug candidates.
- **Execution Timeline**: High-resolution execution benchmarks tracking all stages, equipped with execution mode badges (LLM vs Deterministic).

### F. Storage & Analytics Persistence
- **Storage Service**: Upon completion of the agent pipeline, the `StorageService` persists the final analytical outputs and processing metrics into a local SQLite database (`analytics.db`). This enables long-term defect pattern tracking via the `GET /analytics` dashboard.

### G. Knowledge Base Growth Mechanism (Out-of-Band)
- **Explicit Human Confirmation**: Knowledge Base Growth is strictly an out-of-band workflow and does NOT modify the normal `/submit-bug` pipeline. Speculative LLM remediation or root-cause text is NOT treated as a confirmed resolution. A bug is only eligible for ingestion when a developer explicitly confirms its resolution via `POST /knowledge-base/resolve`.
- **Quality Gates**: The `KnowledgeService` strictly enforces that only high-confidence, unique, and human-confirmed resolutions are allowed into the historical collection.
- **Idempotent Upsert**: Background ChromaDB ingestion leverages deterministic `KB-{submission_id}` identifiers. This guarantees idempotent upserts, preventing duplicate historical records for the same bug.

---

## 3. Execution Pipeline Data Flow

```
1. Bug Submission
       ↓
2. Retrieval (RAG via ChromaDB - Single query)
       ↓
3. Triage Agent (Deterministic)
       ↓
4. Log Analysis Agent (Deterministic)
       ↓
5. Duplicate Detection Agent (Deterministic - NO LLM)
       ↓
6. Root Cause Agent (LLM + Deterministic Fallback)
       ↓
7. Remediation Agent (LLM + Deterministic Fallback)
       ↓
8. Storage (Persists to SQLite analytics.db)
       ↓
9. Structured Findings Dashboard
```

---

## 4. LLM & Configuration Architecture

- **Provider Agnostic**: LLM provider (e.g., Gemini, xAI) is selected via environment variables (e.g., `LLM_PROVIDER`, `LLM_MODEL`).
- **Resilience**: The backend is architected to survive LLM rate-limits or misconfigurations. If an LLM call fails, the pipeline does not crash; instead, the agent issues a warning and invokes a deterministic fallback engine to ensure the user always receives actionable, structured data.
- **Security**: API keys (e.g., `GEMINI_API_KEY`) are managed strictly through server-side environment variables and are never leaked to logs, client responses, or documented directly in repositories.
