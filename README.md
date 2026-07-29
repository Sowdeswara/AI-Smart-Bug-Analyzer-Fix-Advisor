# AI Smart Bug Analyzer

A professional AI-assisted Bug Analysis platform.

## Overview
This platform ingests historical bug reports (from Mozilla, Eclipse, GCC, etc.) into a ChromaDB vector database (176,439 semantic chunks). When a user submits a new bug report, the system leverages Retrieval-Augmented Generation (RAG) to find similar historical bugs and provides a Rule-Based Analysis (to be upgraded to LLM in Milestone 2).

## Features
- **Semantic Search (RAG)**: Retrieves the top 5 historical bugs using `all-MiniLM-L6-v2`.
- **SaaS Dashboard**: A modern React frontend displaying the submitted bug, analysis, retrieval metadata, and matching factors.
- **Batched Ingestion**: Capable of ingesting arbitrary multi-project datasets without memory overhead.

## Quickstart
See `TESTING.md` for running the application locally.
For API docs, see `docs/API_REFERENCE.md`.
For architecture details, see `docs/Architecture.md`.
