"""Vector Store implementation using Chroma."""
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
import chromadb
from chromadb.config import Settings

from .embeddings import BaseEmbeddingModel, EmbeddingModelFactory

class VectorStore:
    """Vector store for managing embeddings using ChromaDB."""

    def __init__(
        self,
        root_dir: Path,
        embedding_model: Optional[Union[str, BaseEmbeddingModel]] = None,
        model_kwargs: Optional[Dict[str, Any]] = None
    ):
        """Initialize the vector store.
        
        Args:
            root_dir: Directory to store vector database files
            embedding_model: Embedding model instance or model type name
            model_kwargs: Additional arguments for model initialization
        """
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize embedding model
        if embedding_model is None:
            # Default to sentence-transformer
            self.embedding_model = EmbeddingModelFactory.get_model("sentence-transformer")
        elif isinstance(embedding_model, str):
            self.embedding_model = EmbeddingModelFactory.get_model(
                embedding_model,
                **(model_kwargs or {})
            )
        else:
            self.embedding_model = embedding_model
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(root_dir),
            settings=Settings(
                anonymized_telemetry=False
            )
        )
        
        # Create or get the default collection
        self.collection = self.client.get_or_create_collection(
            name="blossom_embeddings",
            metadata={
                "hnsw:space": "cosine",  # Use cosine similarity
                "model_type": self.embedding_model.__class__.__name__
            }
        )

    def add_embedding(
        self,
        text: str,
        metadata: Dict[str, Any],
        embedding: Optional[List[float]] = None
    ) -> None:
        """Add a new embedding to the vector store.
        
        Args:
            text: The text content associated with the embedding
            metadata: Additional metadata for the embedding
            embedding: Optional pre-computed embedding vector
        """
        if embedding is None:
            embedding = self.embedding_model.embed_text(text)
            
        self.collection.add(
            documents=[text],
            embeddings=[embedding],
            metadatas=[metadata],
            ids=[metadata["source"]]  # Use source as unique ID
        )

    def search(
        self,
        query: Union[str, List[float]],
        limit: int = 5,
        min_similarity: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Search for similar embeddings.
        
        Args:
            query: Query text or pre-computed embedding vector
            limit: Maximum number of results to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of matching documents with their metadata
        """
        if isinstance(query, str):
            query_embedding = self.embedding_model.embed_text(query)
        else:
            query_embedding = query
            
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        formatted_results = []
        for idx, (doc, meta, distance) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            # Convert distance to similarity (cosine similarity is between -1 and 1)
            similarity = 1 - (distance / 2)
            if similarity >= min_similarity:
                formatted_results.append({
                    "text": doc,
                    "metadata": meta,
                    "similarity": similarity
                })
        
        return formatted_results

    def delete_embedding(self, source: str) -> None:
        """Delete an embedding by its source identifier.
        
        Args:
            source: Source identifier of the embedding to delete
        """
        self.collection.delete(ids=[source])

    def update_embedding(
        self,
        source: str,
        text: str,
        metadata: Dict[str, Any],
        embedding: Optional[List[float]] = None
    ) -> None:
        """Update an existing embedding.
        
        Args:
            source: Source identifier of the embedding to update
            text: New text content
            metadata: New metadata
            embedding: Optional pre-computed embedding vector
        """
        if embedding is None:
            embedding = self.embedding_model.embed_text(text)
            
        # ChromaDB upsert will create or update
        self.collection.upsert(
            ids=[source],
            documents=[text],
            embeddings=[embedding],
            metadatas=[metadata]
        )

    def get_embedding(self, source: str) -> Optional[Dict[str, Any]]:
        """Get an embedding by its source identifier.
        
        Args:
            source: Source identifier of the embedding
            
        Returns:
            Embedding data if found, None otherwise
        """
        try:
            result = self.collection.get(
                ids=[source],
                include=["documents", "metadatas", "embeddings"]
            )
            if result["ids"]:
                return {
                    "text": result["documents"][0],
                    "embedding": result["embeddings"][0],
                    "metadata": result["metadatas"][0]
                }
        except Exception:
            return None
        return None