"""Vector store management for semantic search."""

from pathlib import Path
from typing import List, Optional, Tuple

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from .models import KnowledgeDocument


class VectorStore:
    """Manages document embeddings and semantic search."""
    
    def __init__(
        self,
        persist_dir: Path,
        collection_name: str = "research_documents",
        embedding_model: str = "text-embedding-3-small",
        similarity_threshold: float = 0.8
    ):
        """Initialize the vector store.
        
        Args:
            persist_dir: Directory for persistent storage
            collection_name: Name of the document collection
            embedding_model: Name of the embedding model to use
            similarity_threshold: Minimum similarity score for matches
        """
        self.persist_dir = persist_dir
        self.similarity_threshold = similarity_threshold
        
        # Initialize Chroma client
        self.client = chromadb.Client(
            Settings(
                persist_directory=str(persist_dir),
                anonymized_telemetry=False
            )
        )
        
        # Set up embedding function
        self.embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
            api_key="",  # Load from env
            model_name=embedding_model
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_fn
        )
    
    def add_document(self, document: KnowledgeDocument) -> None:
        """Add a document to the vector store.
        
        Args:
            document: Knowledge document to add
        """
        # Create document embedding
        self.collection.add(
            documents=[document.content],
            metadatas=[document.dict(exclude={"content"})],
            ids=[document.title]
        )
    
    def search(
        self,
        query: str,
        n_results: int = 5
    ) -> List[Tuple[KnowledgeDocument, float]]:
        """Search for documents similar to query.
        
        Args:
            query: Search query
            n_results: Maximum number of results to return
            
        Returns:
            List of (document, similarity_score) tuples
        """
        # Query collection
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        # Process results
        documents = []
        for i, (doc, metadata, distance) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            # Convert distance to similarity score (0-1)
            similarity = 1 - (distance / 2)
            
            # Filter by threshold
            if similarity >= self.similarity_threshold:
                # Reconstruct document
                doc = KnowledgeDocument(
                    content=doc,
                    **metadata
                )
                documents.append((doc, similarity))
        
        return documents
    
    def delete_document(self, title: str) -> None:
        """Delete a document from the vector store.
        
        Args:
            title: Title of document to delete
        """
        self.collection.delete(ids=[title])
    
    def update_document(self, document: KnowledgeDocument) -> None:
        """Update a document in the vector store.
        
        Args:
            document: Updated knowledge document
        """
        # Delete old version
        self.delete_document(document.title)
        
        # Add new version
        self.add_document(document)
    
    def get_similar_documents(
        self,
        document: KnowledgeDocument,
        n_results: int = 5
    ) -> List[Tuple[KnowledgeDocument, float]]:
        """Find documents similar to a given document.
        
        Args:
            document: Reference document
            n_results: Maximum number of results
            
        Returns:
            List of (document, similarity_score) tuples
        """
        return self.search(document.content, n_results)
