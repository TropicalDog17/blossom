"""Global pytest fixtures and configuration."""
import os
import pytest
from pathlib import Path

@pytest.fixture(scope="session")
def project_root():
    """Return the project root directory."""
    return Path(__file__).parent.parent

@pytest.fixture(scope="session")
def test_data_dir():
    """Return the test data directory."""
    return Path(__file__).parent / "data"

@pytest.fixture(scope="session")
def kb_test_dir(test_data_dir):
    """Return the KB test directory."""
    kb_dir = test_data_dir / "kb"
    kb_dir.mkdir(parents=True, exist_ok=True)
    return kb_dir

@pytest.fixture(scope="session")
def vector_store_test_dir(test_data_dir):
    """Return the vector store test directory."""
    vs_dir = test_data_dir / "vector_store"
    vs_dir.mkdir(parents=True, exist_ok=True)
    return vs_dir
