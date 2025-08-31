"""Knowledge Base management for research documents."""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union

import frontmatter
import git
from pydantic import ValidationError

from .models import KnowledgeDocument


class KnowledgeBase:
    """Manages the storage and retrieval of knowledge documents."""
    
    def __init__(self, root_dir: Union[str, Path], git_enabled: bool = True):
        """Initialize the knowledge base.
        
        Args:
            root_dir: Root directory for knowledge documents
            git_enabled: Whether to use Git for versioning
        """
        self.root_dir = Path(root_dir)
        self.git_enabled = git_enabled
        
        # Ensure directory exists
        self.root_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Git repository if enabled
        if git_enabled:
            self._init_git()
    
    def _init_git(self) -> None:
        """Initialize or load Git repository."""
        try:
            self.repo = git.Repo(self.root_dir)
        except git.InvalidGitRepositoryError:
            self.repo = git.Repo.init(self.root_dir)
    
    def _get_document_path(self, title: str) -> Path:
        """Get the file path for a document.
        
        Args:
            title: Document title
            
        Returns:
            Path to the document file
        """
        # Convert title to filename-safe slug
        slug = title.lower().replace(" ", "-")
        return self.root_dir / f"{slug}.md"
    
    def save_document(self, document: KnowledgeDocument) -> Path:
        """Save a knowledge document to the KB.
        
        Args:
            document: Knowledge document to save
            
        Returns:
            Path to the saved document
            
        Raises:
            ValidationError: If document is invalid
        """
        # Update timestamp
        document.updated_at = datetime.now()
        
        # Convert to frontmatter format
        post = frontmatter.Post(
            document.content,
            **document.dict(exclude={"content"})
        )
        
        # Save to file
        file_path = self._get_document_path(document.title)
        frontmatter.dump(post, file_path)
        
        # Commit if Git enabled
        if self.git_enabled:
            self.repo.index.add([str(file_path)])
            self.repo.index.commit(f"Update: {document.title}")
        
        return file_path
    
    def load_document(self, title: str) -> Optional[KnowledgeDocument]:
        """Load a knowledge document from the KB.
        
        Args:
            title: Document title
            
        Returns:
            Loaded document or None if not found
            
        Raises:
            ValidationError: If stored document is invalid
        """
        file_path = self._get_document_path(title)
        if not file_path.exists():
            return None
            
        # Load and parse frontmatter
        post = frontmatter.load(file_path)
        
        # Convert to KnowledgeDocument
        try:
            return KnowledgeDocument(
                content=post.content,
                **post.metadata
            )
        except ValidationError as e:
            # Log error and re-raise
            print(f"Error loading document {title}: {e}")
            raise
    
    def list_documents(self) -> List[str]:
        """List all documents in the KB.
        
        Returns:
            List of document titles
        """
        return [
            p.stem for p in self.root_dir.glob("*.md")
        ]
    
    def search_documents(self, query: str) -> List[KnowledgeDocument]:
        """Search for documents matching a query.
        
        Args:
            query: Search query
            
        Returns:
            List of matching documents
            
        Note: This is a basic implementation. Integration with
        vector store will provide better semantic search.
        """
        results = []
        for title in self.list_documents():
            doc = self.load_document(title)
            if doc and (
                query.lower() in doc.title.lower() or
                query.lower() in doc.content.lower()
            ):
                results.append(doc)
        return results
    
    def delete_document(self, title: str) -> bool:
        """Delete a document from the KB.
        
        Args:
            title: Document title
            
        Returns:
            True if document was deleted, False if not found
        """
        file_path = self._get_document_path(title)
        if not file_path.exists():
            return False
            
        # Delete file
        file_path.unlink()
        
        # Commit if Git enabled
        if self.git_enabled:
            self.repo.index.remove([str(file_path)])
            self.repo.index.commit(f"Delete: {title}")
        
        return True
