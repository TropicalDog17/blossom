"""Tests for the Vector Store module."""
import pytest
import numpy as np
from pathlib import Path
from src.core.vector_store import VectorStore
from tests.fixtures.sample_data import SAMPLE_VECTOR

class TestVectorStore:
    """Test suite for VectorStore class."""

    @pytest.fixture
    def vector_store(self, vector_store_test_dir):
        """Create a test vector store instance."""
        return VectorStore(vector_store_test_dir)

    def test_vector_store_initialization(self, vector_store, vector_store_test_dir):
        """Test vector store initialization with test directory."""
        assert vector_store.root_dir == vector_store_test_dir
        assert vector_store.root_dir.exists()
        assert vector_store.collection is not None

    def test_add_embedding(self, vector_store):
        """Test adding embeddings to the vector store."""
        # Add a test embedding
        vector_store.add_embedding(
            text=SAMPLE_VECTOR["text"],
            embedding=SAMPLE_VECTOR["embedding"],
            metadata=SAMPLE_VECTOR["metadata"]
        )

        # Query to verify it was added
        results = vector_store.search(
            query_embedding=SAMPLE_VECTOR["embedding"],
            limit=1
        )
        
        assert len(results) == 1
        assert results[0]["text"] == SAMPLE_VECTOR["text"]
        assert results[0]["metadata"]["source"] == SAMPLE_VECTOR["metadata"]["source"]

    def test_search_similar(self, vector_store):
        """Test searching for similar embeddings."""
        # Add multiple test embeddings
        embeddings = [
            [0.1, 0.2, 0.3, 0.4, 0.5],
            [0.2, 0.3, 0.4, 0.5, 0.6],
            [0.9, 0.8, 0.7, 0.6, 0.5]
        ]
        texts = [
            "First test document",
            "Second test document",
            "Third test document"
        ]
        
        for text, embedding in zip(texts, embeddings):
            vector_store.add_embedding(
                text=text,
                embedding=embedding,
                metadata={"source": f"test_{text}"}
            )

        # Search with a query similar to the first two documents
        query_embedding = [0.15, 0.25, 0.35, 0.45, 0.55]
        results = vector_store.search(
            query_embedding=query_embedding,
            limit=2
        )
        
        assert len(results) == 2
        # Results should be the first two documents (most similar)
        assert results[0]["text"] in texts[:2]
        assert results[1]["text"] in texts[:2]

    def test_delete_embedding(self, vector_store):
        """Test deleting embeddings from the vector store."""
        # Add a test embedding
        vector_store.add_embedding(
            text=SAMPLE_VECTOR["text"],
            embedding=SAMPLE_VECTOR["embedding"],
            metadata=SAMPLE_VECTOR["metadata"]
        )

        # Delete the embedding
        vector_store.delete_embedding(SAMPLE_VECTOR["metadata"]["source"])

        # Search should return no results
        results = vector_store.search(
            query_embedding=SAMPLE_VECTOR["embedding"],
            limit=1
        )
        assert len(results) == 0

    def test_update_embedding(self, vector_store):
        """Test updating existing embeddings."""
        # Add initial embedding
        vector_store.add_embedding(
            text=SAMPLE_VECTOR["text"],
            embedding=SAMPLE_VECTOR["embedding"],
            metadata=SAMPLE_VECTOR["metadata"]
        )

        # Update with new text and embedding
        updated_text = "Updated text content"
        updated_embedding = [0.6, 0.7, 0.8, 0.9, 1.0]
        
        vector_store.update_embedding(
            source=SAMPLE_VECTOR["metadata"]["source"],
            text=updated_text,
            embedding=updated_embedding,
            metadata=SAMPLE_VECTOR["metadata"]
        )

        # Query with updated embedding
        results = vector_store.search(
            query_embedding=updated_embedding,
            limit=1
        )
        
        assert len(results) == 1
        assert results[0]["text"] == updated_text