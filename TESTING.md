# Testing Guide

This guide explains how to validate the AI Bug Analyzer application locally.

## Prerequisites
Ensure the RAG ingestion pipeline has successfully run and populated ChromaDB:
```bash
python backend/run_pipeline.py --generic backend/data/kaggle/*.csv
```

## Running the Application
1. Start the FastAPI backend:
```bash
cd backend
python main.py
```
2. Start the React frontend:
```bash
cd frontend
npm start
```

## Manual UI Validation
1. Open http://localhost:3000 in your browser.
2. Open `backend/data/test_cases.json`.
3. Pick a test case (e.g., "NullPointerException when loading user profile").
4. Copy the title and description into the React submission form and click Submit.
5. Verify the following components on the Dashboard:
   - **Submitted Bug**: Should display the submitted title and description preview.
   - **Rule-Based Analysis**: Should show a "High/Critical" severity badge for Runtime Exceptions, with appropriate mock root cause and confidence based on historical data.
   - **Recommended Investigation**: Should show a numbered list of fixes.
   - **Historical Similar Bugs**: Should display 5 cards showing similar bugs retrieved from the 176k chunk database.
   - **Retrieval Augmented Generation**: Should show query time (ms) and embedding model.
   - **View Details Modal**: Clicking a bug card should open a modal displaying all metadata and the matching factors (exception type match, stack trace, keywords).

By executing the 20 test cases in `test_cases.json`, you can validate all functional requirements for Milestone 1.
