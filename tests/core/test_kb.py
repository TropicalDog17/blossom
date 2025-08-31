"""Tests for the Knowledge Base (KB) module."""
import pytest
from src.core.kb import KnowledgeBase

def test_kb_initialization(kb_test_dir):
    """Test KB initialization with test directory."""
    kb = KnowledgeBase(kb_test_dir)
    assert kb.root_dir == kb_test_dir
    assert kb.root_dir.exists()

def test_kb_add_document():
    """Test adding a document to the KB."""
    pytest.skip("Implement after KB class is created")
