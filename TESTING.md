# Testing & Validation Guide

This document details the testing and verification procedures for the **AI Smart Bug Analyzer** (Milestone 2).

---

## 1. Automated Test Suites

The backend includes comprehensive test suites covering unit logic, agent explainability, multi-input document ingestion, orchestration, and end-to-end API integration.

To run all automated tests from the `backend/` directory:

```bash
cd backend

# 1. Test Agent Orchestrator (Pipeline flow, single retrieval, failure isolation)
python tests/test_agent_orchestrator.py

# 2. Test Triage Agent (Severity S1-S5, Priority P1-P5, heuristics, explainability)
python tests/test_triage_agent.py

# 3. Test Log Analysis Agent (Java SQL, Python, C++, failure isolation, code paths)
python tests/test_log_analysis_agent.py

# 4. Test Multi-Input Stack Trace Ingestion (PDF, LOG, Pasted Text, Merged flow)
python tests/test_pdf_stack_trace_flow.py

# 5. Test End-to-End API Submission Endpoint
python tests/test_api_submit_bug.py
```

---

## 2. Running the Application Locally

### A. Start the Backend API
```bash
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
python main.py
```
The FastAPI backend will start at `http://127.0.0.1:8000`.

### B. Start the React Frontend
```bash
cd frontend
npm install
npm start
```
The dashboard will open at `http://localhost:3000`.

---

## 3. Manual UI Verification Scenarios

Navigate to `http://localhost:3000/submit` and test the following four scenarios:

### Scenario 1: Direct Form Input (Java SQL Exception)
- **Title**: `CommunicationsException in OrderService`
- **Description**: `Database connection fails intermittently during checkout transaction.`
- **Stack Trace**:
  ```text
  com.mysql.cj.jdbc.exceptions.CommunicationsException: Communications link failure
      at com.mysql.cj.jdbc.exceptions.SQLError.createCommunicationsException(SQLError.java:174)
      at com.mysql.cj.jdbc.MysqlIO.checkErrorPacket(MysqlIO.java:3953)
      at com.mysql.cj.jdbc.MysqlIO.sendCommand(MysqlIO.java:2477)
  ```
- **Expected Result**:
  - **Triage**: Severity `S2 – Critical`, Priority `P1 – Highest`, Category `Database`.
  - **Log Analysis**: Language `Java`, Exception `SQLException (Communications link failure)`, Failure Point `SQLError.createCommunicationsException:174`.
  - **Explainability**: 5-step decision trace and extracted evidence chips.

### Scenario 2: PDF Document Upload Only
- **Title**: `Crash on Startup`
- **Description**: `Application crashes immediately on launch.`
- **Stack Trace**: *(Leave empty)*
- **Attachment**: Upload a `.pdf` containing a Java stack trace.
- **Expected Result**:
  - PDF is parsed seamlessly without form input.
  - Log Analysis extracts Java stack frames and isolates the failure point.

### Scenario 3: LOG / TXT Document Upload Only
- **Title**: `TypeError in Payment Gateway`
- **Description**: `Checkout fails during token validation.`
- **Stack Trace**: *(Leave empty)*
- **Attachment**: Upload a `.log` or `.txt` file containing a Python traceback.
- **Expected Result**:
  - Log Analysis identifies language `Python`, extracts `TypeError`, and locates the failed script and line number.

### Scenario 4: Merged Inputs (Form Text + Attachment)
- **Title**: `Multiple Service Failures`
- **Description**: `Frontend timeout accompanied by backend crash dump.`
- **Stack Trace**: Paste an `IllegalArgumentException` in the textbox.
- **Attachment**: Upload a PDF containing a `NullPointerException`.
- **Expected Result**:
  - Both inputs are merged into `effective_stack_trace` without data loss.
  - Downstream agents evaluate the combined context.

---

## 4. UI Component Checklist

On the **Submission Result Dashboard** (`/result`), verify:

- [x] **Page Title**: Clean header with no temporary badges or decorative emojis.
- [x] **Submitted Bug Details**: Displays title, description, and attached files.
- [x] **Agent Execution Timeline**: High-resolution execution times (`< 1 ms` or sub-millisecond precision) for Retrieval, Triage, Log Analysis, and Storage.
- [x] **Triage Agent Explainability**: Official severity scale (`S1 – Blocker` to `S5 – Trivial / Low`), priority scale (`P1 – Highest` to `P5 – Lowest`), decision process, and evidence chips.
- [x] **Log Analysis Agent Explainability**: Extracted language, exception type, error message, isolated failure point, vertical code path hierarchy, decision process, and evidence chips.
- [x] **Historical Similar Bugs (RAG)**: Top 5 semantic matches from ChromaDB with similarity percentages.
- [x] **Modal Dialog**: Clicking "View Details" on a historical bug card shows full metadata and matching factor breakdown.
