# End-to-End Testing Guide

This document outlines the testing strategy, commands, and expectations for the E2E and Integration test suite for the AI Smart Bug Analyzer & Fix Advisor.

## Overview

The test suite ensures architectural integrity, deterministic execution, fallback logic, and end-to-end functionality of the system without requiring external API keys.

The suite is divided into true End-to-End (E2E) tests that cover the full pipeline, and mocked Integration/Regression tests that isolate specific behaviors (like Duplicate Detection boundaries and LLM fallbacks).

## Test Categories

### True E2E / Integration Pipeline Tests
- **`test_full_pipeline.py`**: Submits a bug through the complete `/submit-bug` endpoint, verifying that all agents execute chronologically (Retrieval → Triage → Log Analysis → Duplicate Detection → Root Cause → Remediation → Storage) and successfully persist to the database. LLMs are mocked to ensure zero cost and determinism.
- **`test_knowledge_growth_e2e.py`**: Verifies the Knowledge Base Growth mechanism. Tests the `/knowledge-base/resolve` endpoint for accepted/queued status, validates actual ChromaDB ingestion using an isolated temporary database, and ensures idempotency and rejection cases work.
- **`test_analytics_e2e.py`**: Tests the `/analytics` endpoint with isolated database records to verify correct aggregation, avoiding pollution from local/production databases.
- **`test_performance_smoke.py`**: Submits 10 representative bugs to ensure no system crashes, API validity, Analytics consistency, and no SQLite corruption.

### Mocked Integration & Regression Tests
- **`test_duplicate_boundaries.py`**: Mocks the `RetrievalService` and `calculate_matching_factors` to test exact boundary conditions for Duplicate Detection (e.g., 66.3% -> Potential Duplicate, 88%+ -> Confirmed Duplicate).
- **`test_fallback_mode.py`**: Mocks the LLM calls to simulate unavailable APIs or exceptions. Verifies that the system degrades gracefully and deterministically provides Root Cause and Remediation outputs.
- **`test_regression_guards.py`**: Strictly tests architectural invariants:
  - `RetrievalService` executes exactly once.
  - `Duplicate Detection Agent` executes *before* `Root Cause Agent`.
  - `Root Cause Agent` executes *before* `Remediation Agent`.
  - The Knowledge Base Growth ingestion does NOT trigger during a standard bug submission.

## Mocked vs Live Tests

All automated tests strictly use **mocked LLMs** (`patch`) or temporary databases to prevent side effects, network dependency, and API token usage. Real Gemini, OpenAI, or xAI API testing is reserved for manual/live verification and is not required to pass CI/CD.

## Prerequisites

Ensure all dependencies are installed:
```bash
cd backend
pip install -r requirements.txt
```

## Running the Tests

To run the full E2E test suite:
```bash
python -m pytest backend/tests/e2e -v
```

To run all backend tests (unit + e2e):
```bash
python -m pytest backend/tests -v
```

## Cleanup Behavior

Tests that interact with data layers (`test_knowledge_growth_e2e.py`, `test_analytics_e2e.py`, `test_performance_smoke.py`) use Python's `tempfile` to dynamically mount an isolated temporary `DATA_DIR` and `CHROMA_PERSIST_DIR`. These directories are destroyed using `shutil.rmtree()` during teardown to guarantee that the production `analytics.db` and local `.chroma_db` remain unpolluted.

## Troubleshooting

- **Test Isolation Failures**: If the `test_knowledge_growth_e2e.py` fails with unique constraint issues, ensure the teardown/setup runs properly. FastApi's `TestClient` uses synchronous operations which normally completes ingestion.
- **Chronological Execution Order Mismatch**: Ensure that `AgentOrchestrator` execution list is strictly respected and the `agent_executions` response block appending order in `api/bug_submission.py` matches the real execution order.
