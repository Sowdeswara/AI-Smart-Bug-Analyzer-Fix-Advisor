"""
test_retrieval.py

Helper script to query ChromaDB after the pipeline runs, 
verifying that chunks were successfully embedded and are semantically retrievable.
"""

import sys
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))

from data_pipeline.embedder import EmbeddingManager

def test_semantic_search():
    print("Initializing Embedder...")
    manager = EmbeddingManager()
    collection = manager.get_or_create_collection()

    count = collection.count()
    print(f"Total chunks in ChromaDB: {count}")

    if count == 0:
        print("Error: No chunks found in database.")
        sys.exit(1)

    queries = [
        "How to fix NullPointerException in content assist",
        "segmentation fault on startup",
        "intermittent crash when downloading large files"
    ]

    for query in queries:
        print(f"\n--- Query: '{query}' ---")
        query_embedding = manager.generate_embeddings([query])[0]
        
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=2,
            include=["documents", "metadatas", "distances"]
        )

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]
        
        for i, (doc, meta, dist) in enumerate(zip(documents, metadatas, distances)):
            print(f"Result {i+1} (Distance: {dist:.4f}, Bug ID: {meta.get('bug_id')})")
            print(f"Text Snippet: {doc[:150]}...")

if __name__ == "__main__":
    test_semantic_search()
