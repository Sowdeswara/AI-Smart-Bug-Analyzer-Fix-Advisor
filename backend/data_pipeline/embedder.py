"""
embedder.py

Handles embedding generation and vector store persistence.

Uses `sentence-transformers` to generate embeddings for semantic chunks,
and stores them in a local ChromaDB instance for later RAG retrieval.
"""

from typing import Any, Dict, List

import chromadb
from chromadb.api.models.Collection import Collection

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class EmbeddingManager:
    """
    Manages the lifecycle of the embedding model and vector database connection.

    Model initialization is lazy — the sentence-transformer is only loaded
    into memory on the first call to `generate_embeddings`.
    """

    def __init__(self) -> None:
        self._model = None
        self._chroma_client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR))
        self._collection_name = settings.CHROMA_COLLECTION_NAME

    def _get_model(self) -> Any:
        """Lazy-load the sentence transformer model."""
        if self._model is None:
            logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
            # Importing here prevents the heavy torch dependency from slowing
            # down CLI startup unless we actually reach the embedding stage.
            from sentence_transformers import SentenceTransformer
            try:
                self._model = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
            except Exception:
                self._model = SentenceTransformer(settings.EMBEDDING_MODEL)
        return self._model

    def get_or_create_collection(self) -> Collection:
        """Get the ChromaDB collection, creating it if it doesn't exist."""
        return self._chroma_client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate dense vector embeddings for a batch of strings.

        Args:
            texts: List of strings (chunk text).

        Returns:
            List of embeddings (lists of floats).
        """
        if not texts:
            return []

        model = self._get_model()
        logger.debug("Generating embeddings for %d texts...", len(texts))
        
        # model.encode returns a numpy array or tensor; we convert to list of floats
        # which is what ChromaDB expects if we supply embeddings manually.
        embeddings = model.encode(
            texts,
            batch_size=32,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()

    def store_chunks(self, chunks: List[Dict[str, Any]]) -> int:
        """
        Generate embeddings for chunk texts and store them in ChromaDB in batches.

        Args:
            chunks: Output of `chunker.chunk_reports`. Each chunk dict must
                contain "chunk_id", "text", and "metadata".

        Returns:
            The number of chunks successfully stored.
        """
        import time
        if not chunks:
            logger.debug("No chunks to store.")
            return 0

        total_chunks = len(chunks)
        batch_size = settings.EMBEDDING_BATCH_SIZE
        total_batches = (total_chunks + batch_size - 1) // batch_size

        collection = self.get_or_create_collection()
        stored_count = 0

        logger.info(
            "Starting batched ingestion: %d chunks across %d batches (batch_size=%d).",
            total_chunks, total_batches, batch_size
        )

        start_time = time.perf_counter()

        for i in range(total_batches):
            batch_start = i * batch_size
            batch_end = min((i + 1) * batch_size, total_chunks)
            batch = chunks[batch_start:batch_end]

            ids = [chunk["chunk_id"] for chunk in batch]
            documents = [chunk["text"] for chunk in batch]
            metadatas = [chunk["metadata"] for chunk in batch]

            embeddings = self.generate_embeddings(documents)
            
            lengths = {
                "ids": len(ids),
                "documents": len(documents),
                "embeddings": len(embeddings),
                "metadatas": len(metadatas),
            }
            if len(set(lengths.values())) != 1:
                logger.error("Length mismatch in ChromaDB payload for batch %d: %s", i + 1, lengths)
                raise ValueError(f"Length mismatch in ChromaDB payload for batch {i + 1}: {lengths}")
            
            try:
                collection.upsert(
                    ids=ids,
                    documents=documents,
                    embeddings=embeddings,
                    metadatas=metadatas
                )
                stored_count += len(batch)
                
                elapsed = time.perf_counter() - start_time
                avg_time_per_batch = elapsed / (i + 1)
                remaining_batches = total_batches - (i + 1)
                est_remaining_time = remaining_batches * avg_time_per_batch
                
                logger.info(
                    "Batch %d/%d complete | Chunks: %d/%d | Elapsed: %.1fs | Est. remaining: %.1fs",
                    i + 1, total_batches, stored_count, total_chunks, elapsed, est_remaining_time
                )
            except Exception as exc:
                logger.error("Failed to store chunks in ChromaDB on batch %d: %s", i + 1, exc)
                raise

        logger.info("Successfully stored all %d chunks in ChromaDB.", stored_count)
        return stored_count
