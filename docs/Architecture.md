# System Architecture

## Overview
The AI Bug Analyzer is composed of three main layers:
1. **Frontend (React)**: Modern SaaS dashboard for viewing bug analysis and historical matches.
2. **Backend API (FastAPI)**: Orchestrates the document parsing, preprocessing, and RAG retrieval.
3. **Data Pipeline**: A batching ingestion engine that normalizes historical bug datasets and populates ChromaDB.

## Milestone 1 Workflow
1. User submits a bug via the React UI (`POST /submit-bug`).
2. The backend extracts text from any uploaded files (`utils`, `document_processors`).
3. Text is cleaned and merged (`preprocessing`).
4. `retrieval_service` embeds the text using `SentenceTransformer` and queries `ChromaDB`.
5. `matching_service` computes matching factors for each retrieved historical bug.
6. `rule_analysis_service` generates mock analysis metrics based on the retrieved subset.
7. Structured JSON is returned to the frontend and rendered in the dashboard.

## Next Steps (Milestone 2)
The `rule_analysis_service` will be replaced with `llm_service`, connecting to an LLM provider (e.g. Gemini) to generate real, contextual analysis using the RAG subset as prompt context.
