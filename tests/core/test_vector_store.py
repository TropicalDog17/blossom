"""Tests for the Vector Store module."""
import pytest
from src.core.vector_store import VectorStore

def test_vector_store_initialization(vector_store_test_dir):
    """Test vector store initialization with test directory."""
    store = VectorStore(vector_store_test_dir)
    assert store.root_dir == vector_store_test_dir
    assert store.root_dir.exists()

def test_vector_store_add_embedding():
    """Test adding embeddings to the vector store."""
    pytest.skip("Implement after VectorStore class is created")
