# Testing & Validation Guide

This document details the testing and verification procedures for the **AI Smart Bug Analyzer** (Milestone 4).

---

## 1. Automated Test Suites

The backend includes a comprehensive, 73-test suite covering unit logic, multi-input document ingestion, pipeline orchestration, integration scenarios, and End-to-End (E2E) flows. All tests are designed to run deterministically and cost-free by utilizing mocked LLM endpoints and isolated temporary databases.

### A. Current Test Results
- **Backend Unit & Integration Tests**: 73/73 Passing
- **Backend E2E / Pipeline Tests**: 18/18 Passing
- **Frontend Production Build**: Successful

### B. Running the Tests

To run the full backend suite (Unit + Integration + E2E):

```bash
cd backend
python -m pytest tests -v
```

To run exclusively the E2E and integration-pipeline suite:

```bash
python -m pytest tests/e2e -v
```

To test the frontend production build:

```bash
cd frontend
npm run build
```

---

## 2. Test Architecture & Isolation

The automated tests are structured into two distinct categories:

### Unit & Integration Tests (`tests/`)
These test individual deterministic components (like the Document Processors, Triage Agent, Log Analysis Agent) and isolated mock interactions with the LLM configurations.

### E2E / Integration-Style Tests (`tests/e2e/`)
These test the full system workflows. **Note**: These are not fully external black-box UI tests; they are API-level pipeline tests that utilize mocked external dependencies to guarantee reproducible CI/CD execution without API costs or data pollution.

- **Mocked Dependencies**: External calls to Gemini/xAI/OpenAI are mocked. Fallback logic is tested explicitly.
- **Isolated Databases**: Tests interacting with SQLite (`analytics.db`) and ChromaDB (Knowledge Base Growth) dynamically generate temporary directories using `tempfile`. These are destroyed during teardown to prevent polluting the local or production `DATA_DIR` and `CHROMA_DIR`.

---

## 3. Running the Application Locally

### A. Start the Backend API
Ensure your `.env` contains your LLM configuration (e.g., `LLM_PROVIDER`, `GEMINI_API_KEY`). **Never commit your `.env` file.**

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

For development mode:
```bash
cd frontend
npm install
npm start
```
The dashboard will open at `http://localhost:3000`.

---

## 4. Manual Verification Scenarios

For manual verification, you can run the system locally and observe the following behaviors:

### Scenario 1: Expected Execution Flow
The pipeline must strictly execute in this order, visible in the UI Timeline:
1. Retrieval
2. Triage Agent
3. Log Analysis Agent
4. Duplicate Detection Agent
5. Root Cause Agent
6. Remediation Agent
7. Storage (Analytics)

### Scenario 2: LLM Mode Execution (Golden Path)
- **Action**: Submit a bug with a clear stack trace and a valid LLM configuration.
- **Expected Result**: Root Cause and Remediation complete successfully and display the **LLM** execution badge.

### Scenario 3: Deterministic Fallback Execution
- **Action**: Submit a bug with an invalid or empty LLM API key.
- **Expected Result**: The pipeline does not crash. Root Cause and Remediation display the **Deterministic** execution badge, outputting rule-based mappings.

### Scenario 4: Knowledge Base Growth & Analytics
- **Action**: View `http://localhost:8000/analytics` to see historical data.
- **Action**: Submit a `POST /knowledge-base/resolve` with a valid `submission_id` and `resolved=true`.
- **Expected Result**: The request is Accepted (202), and the backend logs will indicate an idempotent ChromaDB ingestion (`KB-{submission_id}`).
