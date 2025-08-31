"""Tests for the Knowledge Base (KB) module."""
import pytest
from pathlib import Path
from src.core.kb import KnowledgeBase
from tests.fixtures.sample_data import SAMPLE_KB_DOCUMENT

class TestKnowledgeBase:
    """Test suite for KnowledgeBase class."""

    @pytest.fixture
    def kb(self, kb_test_dir):
        """Create a test KB instance."""
        return KnowledgeBase(kb_test_dir)

    def test_kb_initialization(self, kb, kb_test_dir):
        """Test KB initialization with test directory."""
        assert kb.root_dir == kb_test_dir
        assert kb.root_dir.exists()

    def test_add_document(self, kb):
        """Test adding a document to the KB."""
        doc_id = "test_doc"
        kb.add_document(doc_id, SAMPLE_KB_DOCUMENT)
        
        # Verify document was added
        assert kb.get_document(doc_id) == SAMPLE_KB_DOCUMENT
        
        # Check metadata was extracted
        metadata = kb.get_metadata(doc_id)
        assert metadata["title"] == "Test Document"
        assert metadata["date"] == "2024-03-20"
        assert "test" in metadata["tags"]
        assert metadata["reliability"] == "high"

    def test_list_documents(self, kb):
        """Test listing all documents in the KB."""
        # Add multiple documents
        docs = {
            "doc1": "---\ntitle: Doc 1\ndate: 2024-03-20\n---\nContent 1",
            "doc2": "---\ntitle: Doc 2\ndate: 2024-03-21\n---\nContent 2"
        }
        for doc_id, content in docs.items():
            kb.add_document(doc_id, content)
        
        # List documents
        doc_list = kb.list_documents()
        assert len(doc_list) == 2
        assert all(doc["id"] in docs for doc in doc_list)

    def test_update_document(self, kb):
        """Test updating an existing document."""
        doc_id = "update_test"
        
        # Add initial document
        kb.add_document(doc_id, SAMPLE_KB_DOCUMENT)
        
        # Update document
        updated_content = """---
title: Updated Document
date: 2024-03-21
tags: [test, updated]
reliability: medium
---

Updated content"""
        
        kb.update_document(doc_id, updated_content)
        
        # Verify update
        updated = kb.get_document(doc_id)
        assert updated == updated_content
        
        # Check metadata was updated
        metadata = kb.get_metadata(doc_id)
        assert metadata["title"] == "Updated Document"
        assert metadata["reliability"] == "medium"

    def test_delete_document(self, kb):
        """Test deleting a document."""
        doc_id = "delete_test"
        
        # Add document
        kb.add_document(doc_id, SAMPLE_KB_DOCUMENT)
        
        # Delete document
        kb.delete_document(doc_id)
        
        # Verify deletion
        with pytest.raises(FileNotFoundError):
            kb.get_document(doc_id)

    def test_search_documents(self, kb):
        """Test searching documents by metadata."""
        # Add documents with different tags
        docs = {
            "doc1": """---
title: AI in Healthcare
date: 2024-03-20
tags: [ai, healthcare]
---
Content about AI in healthcare""",
            "doc2": """---
title: Machine Learning Basics
date: 2024-03-21
tags: [ai, ml]
---
Basic ML concepts""",
            "doc3": """---
title: Healthcare Ethics
date: 2024-03-22
tags: [healthcare, ethics]
---
Healthcare ethics discussion"""
        }
        
        for doc_id, content in docs.items():
            kb.add_document(doc_id, content)
        
        # Search by tag
        ai_docs = kb.search_documents(tags=["ai"])
        assert len(ai_docs) == 2
        
        healthcare_docs = kb.search_documents(tags=["healthcare"])
        assert len(healthcare_docs) == 2
        
        # Search by multiple criteria
        specific_docs = kb.search_documents(
            tags=["ai"],
            title_contains="Healthcare"
        )
        assert len(specific_docs) == 1