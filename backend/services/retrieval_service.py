import time
from typing import Any, Dict, List, Tuple

from config import settings
from data_pipeline.embedder import EmbeddingManager
from utils.logger import get_logger

logger = get_logger(__name__)

# Lazy initialization of embedder
_embedder = None


def _get_embedder() -> EmbeddingManager:
    global _embedder
    if _embedder is None:
        _embedder = EmbeddingManager()
    return _embedder


def initialize_embedder() -> None:
    """Initialize the embedding model and ChromaDB collection once at startup."""
    logger.info("Initializing EmbeddingManager and ChromaDB collection...")
    embedder = _get_embedder()
    embedder._get_model()
    embedder.get_or_create_collection()
    logger.info("Embedding model and ChromaDB collection initialized successfully.")


def retrieve_similar_bugs(
    query_text: str, top_k: int = 5
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Retrieve the top K most similar historical bugs from ChromaDB.

    Returns:
        Tuple containing:
        - List of retrieved bug dictionaries containing metadata and distance.
        - Retrieval metadata dictionary (query time, count, model).
    """
    start_time = time.perf_counter()
    embedder = _get_embedder()
    collection = embedder.get_or_create_collection()

    logger.info("Retrieving top %d similar bugs from ChromaDB...", top_k)
    t_emb_start = time.perf_counter()
    query_embeddings = embedder.generate_embeddings([query_text])
    t_emb_end = time.perf_counter()
    logger.info("Embedding generation took %.3f seconds.", t_emb_end - t_emb_start)

    t_db_start = time.perf_counter()
    results = collection.query(
        query_embeddings=query_embeddings,
        n_results=top_k,
        include=["metadatas", "distances", "documents"],
    )
    t_db_end = time.perf_counter()
    logger.info("ChromaDB query took %.3f seconds.", t_db_end - t_db_start)

    query_time_ms = int((time.perf_counter() - start_time) * 1000)

    retrieved_bugs = []
    if results["ids"] and len(results["ids"]) > 0:
        # Results are lists of lists (one per query). We only have 1 query.
        ids = results["ids"][0]
        distances = results["distances"][0]
        metadatas = results["metadatas"][0]
        documents = results["documents"][0]

        for i in range(len(ids)):
            metadata = metadatas[i] or {}
            
            # Normalize fields to ensure they exist
            bug_id = metadata.get("bug_id", ids[i])
            project = metadata.get("source", "Unknown").capitalize()
            summary = metadata.get("title", "No summary available.")
            severity = metadata.get("severity", "normal")
            status = metadata.get("status", "NEW")
            resolution = metadata.get("resolution", "")
            component = metadata.get("component", "Unknown")
            
            # Convert L2 distance to an approximate percentage (0 to 100)
            # Distance 0 = 100%, Distance 1.0 = ~50%, Distance 2.0 = 0%
            distance = distances[i]
            similarity = max(0, min(100, int((1.0 - (distance / 2.0)) * 100)))

            retrieved_bugs.append({
                "project": project,
                "bug_id": bug_id,
                "summary": summary,
                "similarity": similarity,
                "severity": severity,
                "status": status,
                "resolution": resolution,
                "component": component,
                "description": documents[i],
            })

    logger.info("Retrieved %d bugs in %d ms.", len(retrieved_bugs), query_time_ms)

    retrieval_metadata = {
        "query_time_ms": query_time_ms,
        "retrieved_count": len(retrieved_bugs),
        "embedding_model": settings.EMBEDDING_MODEL,
    }

    return retrieved_bugs, retrieval_metadata
