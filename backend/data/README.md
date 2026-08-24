# Raw Datasets Directory

This directory is intended to hold the raw CSV datasets downloaded from Kaggle (e.g., `mozilla_bug_report_data.csv`, `eclipse_bug_report_data.csv`).

To keep the repository lightweight, raw datasets and the compiled `chroma_db` vector database are explicitly **ignored** by Git.

## Downloading Datasets
Run `python download_datasets.py` for instructions on how to acquire the Kaggle dataset.

Place the CSV files in `backend/data/kaggle/`.

## Rebuilding the Vector Database
Once the CSV files are downloaded, you can rebuild the ChromaDB locally by running the ingestion pipeline:

```bash
cd backend
python run_pipeline.py --generic data/kaggle/*.csv
```

This will preprocess the bug reports, generate semantic embeddings, and populate `backend/chroma_db/`.
