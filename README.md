# AI Smart Bug Analyzer & Fix Advisor

## Project Overview

The AI Smart Bug Analyzer & Fix Advisor is an intelligent bug analysis platform designed to automate software defect triage using Retrieval-Augmented Generation (RAG) and a Multi-Agent Architecture. The system analyzes bug reports, stack traces, and error logs to identify duplicate issues, retrieve similar historical defects, determine probable root causes, and recommend potential fixes.

The application combines semantic search, vector databases, and specialized AI agents to assist developers in reducing manual debugging effort and improving issue resolution time.

---

## Problem Statement

Software development teams receive large numbers of bug reports from different users and testing environments. Manually analyzing these reports is time-consuming and often leads to:

* Duplicate bug reports
* Incorrect issue prioritization
* Slow root cause identification
* Repeated debugging efforts
* Increased software maintenance cost

Traditional keyword-based search techniques fail to understand the semantic meaning of bug reports, making historical issue retrieval inefficient.

This project addresses these challenges by leveraging semantic retrieval, vector databases, and intelligent agent-based analysis.

---

## Objectives

The primary objectives of this project are:

* Automate software bug analysis.
* Identify semantically similar historical bug reports.
* Detect duplicate issues using vector similarity.
* Generate probable root cause analysis.
* Recommend potential fixes using historical knowledge.
* Reduce manual debugging effort.
* Improve developer productivity.
* Demonstrate the practical application of Retrieval-Augmented Generation (RAG) in software engineering.

---

## Key Features

### Bug Submission Module

Supports submission of bug reports through structured input containing:

* Bug Title
* Description
* Stack Trace
* Error Logs
* Expected Behaviour
* Actual Behaviour

---

### Historical Knowledge Base

Maintains a searchable repository of historical bug reports collected from public datasets.

The knowledge base is indexed using embeddings and stored inside ChromaDB for semantic retrieval.

---

### Retrieval-Augmented Generation (RAG)

Instead of generating responses solely from an LLM, the system first retrieves the most relevant historical bug reports from the vector database.

This improves:

* Accuracy
* Explainability
* Consistency
* Context awareness

---

### Semantic Search

Uses sentence embeddings to retrieve semantically similar bug reports instead of relying on exact keyword matching.

---

### Multi-Agent Architecture

The system consists of specialized AI agents responsible for different stages of bug analysis.

Each agent performs a dedicated task before passing its output to the next stage.

---

### Duplicate Bug Detection

Identifies previously reported issues using vector similarity search.

---

### Root Cause Analysis

Analyzes retrieved historical defects to determine the most probable underlying cause.

---

### Fix Recommendation

Provides possible solutions based on similar resolved bugs stored in the knowledge base.

---

### REST API

The backend exposes RESTful APIs using FastAPI.

Interactive API documentation is available through Swagger UI.

---

## System Architecture

Describe the overall workflow.

User submits bug report

↓

Input Validation

↓

Text Preprocessing

↓

Embedding Generation

↓

Vector Database Search (ChromaDB)

↓

Multi-Agent Analysis

↓

Duplicate Detection

↓

Root Cause Analysis

↓

Fix Recommendation

↓

Response Generation

---

## Project Workflow

The workflow consists of the following stages:

### Step 1

User submits a bug report through the application.

### Step 2

The bug description is cleaned and preprocessed.

### Step 3

Sentence embeddings are generated.

### Step 4

Embeddings are searched against ChromaDB.

### Step 5

The retrieved historical bugs are passed to the AI agents.

### Step 6

Agents collaboratively analyze:

* Duplicate probability
* Root cause
* Severity
* Similar issues
* Suggested resolution

### Step 7

The final response is returned to the user.

---

## Technology Stack

### Backend

* FastAPI
* Python

### Vector Database

* ChromaDB

### Embedding Model

* Sentence Transformers

### Machine Learning

* Transformers
* Semantic Similarity

### API Documentation

* Swagger UI

### Data Processing

* Pandas
* NumPy

### Development

* Visual Studio Code
* Git
* GitHub

---

## Datasets

The knowledge base is constructed using publicly available software defect repositories.

### Mozilla Bugzilla

Provides real-world bug reports, issue descriptions, resolutions, and metadata from Mozilla software projects.

Used for:

* Historical bug retrieval
* Semantic similarity search
* Root cause analysis

---

### Eclipse Bugzilla

Contains bug reports collected from Eclipse projects.

Used for:

* Duplicate bug detection
* Historical context retrieval
* Resolution recommendation

---

### Apache Bugzilla

Includes software defect reports from Apache Foundation projects.

Used for:

* Root cause identification
* Historical fix recommendation
* Component-based retrieval

---

### GitBugs Dataset

A large-scale collection of bug reports gathered from GitHub, Jira, and Bugzilla.

Used for:

* Building a comprehensive vector database
* Improving semantic search quality
* Supporting duplicate detection
* Enhancing retrieval accuracy

---

## Vector Database

The project uses ChromaDB as the vector database.

Each historical bug report is converted into dense vector embeddings using a Sentence Transformer model and indexed for efficient semantic retrieval.

Each document stored in the vector database contains:

* Bug ID
* Title
* Description
* Stack Trace
* Resolution
* Root Cause
* Severity
* Component
* Priority
* Metadata

This enables context-aware retrieval of historical software defects.

---

## Embedding Generation

Bug reports are transformed into high-dimensional vector representations using a pre-trained Sentence Transformer model.

These embeddings capture semantic relationships between bug reports, allowing similar issues to be identified even when different terminology is used.

---

## Multi-Agent Workflow

The analysis pipeline consists of specialized agents.

### Triage Agent

Categorizes the incoming bug report and determines its initial processing strategy.

### Retrieval Agent

Queries ChromaDB to retrieve the most relevant historical bug reports.

### Duplicate Detection Agent

Calculates semantic similarity between the incoming report and historical defects.

### Root Cause Analysis Agent

Analyzes retrieved context to infer the most probable cause of the issue.

### Fix Recommendation Agent

Generates solution recommendations based on historical resolutions.

### Response Aggregation Agent

Combines outputs from all agents into a structured final response.

---

## API Endpoints

Document your implemented endpoints in a table, for example:

| Method | Endpoint    | Description              |
| ------ | ----------- | ------------------------ |
| POST   | /submit-bug | Submit a new bug report  |
| POST   | /analyze    | Analyze submitted bug    |
| GET    | /history    | Retrieve historical bugs |
| GET    | /health     | Health check             |

Adjust this table to match your actual implementation.

---

## Folder Structure

```text
AI-Smart-Bug-Analyzer-And-Fix-Advisor/
│
├── frontend/
│
├── backend/
│   ├── api/
│   ├── bug_submission/
│   ├── preprocessing/
│   ├── embeddings/
│   ├── vectordb/
│   ├── rag/
│   ├── agents/
│   │   ├── triage_agent.py
│   │   ├── log_analysis_agent.py
│   │   ├── duplicate_detection_agent.py
│   │   ├── root_cause_agent.py
│   │   └── remediation_agent.py
│   ├── models/
│   ├── services/
│   ├── utils/
│   └── main.py
│
├── datasets/
├── docs/
├── README.md
├── requirements.txt
├── LICENSE
└── .gitignore
```

---

## Future Enhancements

Potential future improvements include:

* Integration with GitHub Issues, Jira, and Azure DevOps.
* Support for multilingual bug reports.
* Fine-tuning embedding models on software engineering datasets.
* Automatic severity prediction.
* Bug assignment recommendation.
* Patch generation using Large Language Models.
* CI/CD integration for automated defect analysis.
* Dashboard for bug analytics and visualization.

---


## Acknowledgements

This project was developed as part of the Infosys Springboard Virtual Internship 7.0 under the Artificial Intelligence domain. Public software defect datasets and open-source technologies were used to demonstrate the application of Retrieval-Augmented Generation and Multi-Agent Systems in intelligent software bug analysis.

---

