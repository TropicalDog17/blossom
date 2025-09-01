"""Store stage of the research pipeline."""
from typing import Dict, Any, Optional
from datetime import datetime
import yaml
from src.core.kb import KnowledgeBase
from src.core.vector_store import VectorStore
from src.core.models import KnowledgeDocument

class StoreStage:
    """Store stage for saving knowledge documents."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Store stage.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = config or {}
        self.kb_config = self.config.get("core", {}).get("kb", {})
        self.vector_store_config = self.config.get("core", {}).get("vector_store", {})
        
        # Initialize knowledge base
        kb_root = self.kb_config.get("root_dir", "kb/topics")
        self.kb = KnowledgeBase(kb_root)
        
        # Initialize vector store
        vs_root = self.vector_store_config.get("root_dir", "data/vector_store")
        self.vector_store = VectorStore(vs_root)

    def _generate_doc_id(self, document: KnowledgeDocument) -> str:
        """Generate a unique document ID.
        
        Args:
            document: Knowledge document
            
        Returns:
            Document ID string
        """
        # Create slug from title
        slug = document.title.lower()
        slug = slug.replace(" ", "-")
        slug = "".join(c for c in slug if c.isalnum() or c == "-")
        
        # Add date prefix
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        return f"{date_str}-{slug}"

    def _format_frontmatter(self, document: KnowledgeDocument) -> Dict[str, Any]:
        """Format document metadata as YAML frontmatter.
        
        Args:
            document: Knowledge document
            
        Returns:
            Frontmatter dictionary
        """
        return {
            "title": document.title,
            "date": document.created_at.strftime("%Y-%m-%d"),
            "domain": document.domain.value,
            "topic_type": document.topic_type.value,
            "tags": document.tags,
            # Minimum fields required by KB validator
            "version": "1.0.0",
            "topics": ["general"],
            "sources": [
                {
                    "url": source.url,
                    "title": source.title,
                    "type": source.type.value
                }
                for source in document.sources
            ],
            "methodology": document.methodology,
            "validation": {
                "validated_at": document.validation_info.validated_at.strftime("%Y-%m-%d"),
                "validated_by": document.validation_info.validated_by,
                "method": document.validation_info.method,
                "score": document.validation_info.score,
                "notes": document.validation_info.notes
            }
        }

    def _format_markdown(self, document: KnowledgeDocument) -> str:
        """Format document as Markdown with frontmatter.
        
        Args:
            document: Knowledge document
            
        Returns:
            Formatted Markdown string
        """
        frontmatter = yaml.dump(
            self._format_frontmatter(document),
            default_flow_style=False,
            sort_keys=False
        )
        
        return f"---\n{frontmatter}---\n\n{document.content}"

    def process(self, document: KnowledgeDocument) -> str:
        """Store a knowledge document.
        
        Args:
            document: Knowledge document to store
            
        Returns:
            Document ID
        """
        # Generate document ID
        doc_id = self._generate_doc_id(document)
        
        # Format as Markdown with frontmatter
        markdown = self._format_markdown(document)
        
        # Store in knowledge base
        self.kb.add_document(doc_id, markdown)
        
        # Add to vector store
        self.vector_store.add_embedding(
            text=document.content,
            embedding=None,  # Let VectorStore compute real embeddings
            metadata={
                "source": doc_id,
                "title": document.title,
                "domain": document.domain.value,
                "topic_type": document.topic_type.value,
                "tags": document.tags
            }
        )
        
        return doc_id
