"""Knowledge Base (KB) implementation."""
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
import yaml
import frontmatter
import git
from datetime import datetime

from .topic import TopicManager, Topic

class KnowledgeBase:
    """Knowledge Base for managing research documents."""

    def __init__(self, root_dir: Path):
        """Initialize the knowledge base.
        
        Args:
            root_dir: Directory to store KB documents
        """
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize git repository if not exists
        self.git_dir = self.root_dir / ".git"
        if not self.git_dir.exists():
            self.repo = git.Repo.init(self.root_dir)
        else:
            self.repo = git.Repo(self.root_dir)
            
        # Initialize topic manager
        self.topic_manager = TopicManager(self.root_dir)

    def _get_file_path(self, doc_id: str) -> Path:
        """Get the full file path for a document ID."""
        return self.root_dir / f"{doc_id}.md"

    def _parse_frontmatter(self, content: str) -> tuple[Dict[str, Any], str]:
        """Parse YAML frontmatter from document content."""
        doc = frontmatter.loads(content)
        return doc.metadata, doc.content

    def _validate_metadata(self, metadata: Dict[str, Any]) -> None:
        """Validate required metadata fields."""
        required_fields = ["title", "date", "version", "topics", "tags"]
        missing = [field for field in required_fields if field not in metadata]
        if missing:
            raise ValueError(f"Missing required metadata fields: {', '.join(missing)}")
            
        # Validate version format (major.minor.patch)
        version = metadata["version"]
        try:
            major, minor, patch = map(int, version.split("."))
        except (ValueError, AttributeError):
            raise ValueError("Version must be in format: major.minor.patch")
            
        # Validate topics exist
        for topic_name in metadata["topics"]:
            if not self.topic_manager.get_topic(topic_name):
                raise ValueError(f"Topic not found: {topic_name}")
                
        # Validate tags format
        if not isinstance(metadata["tags"], list):
            raise ValueError("Tags must be a list")

    def add_document(self, doc_id: str, content: str) -> None:
        """Add a new document to the KB.
        
        Args:
            doc_id: Unique identifier for the document
            content: Document content with YAML frontmatter
        """
        file_path = self._get_file_path(doc_id)
        if file_path.exists():
            raise FileExistsError(f"Document {doc_id} already exists")

        # Validate frontmatter
        metadata, _ = self._parse_frontmatter(content)
        self._validate_metadata(metadata)

        # Write document
        file_path.write_text(content)

        # Add to topics
        for topic_name in metadata["topics"]:
            topic = self.topic_manager.get_topic(topic_name)
            if topic:
                topic.add_document(doc_id)
        self.topic_manager._save_topics()

        # Commit to git
        self.repo.index.add([str(file_path)])
        self.repo.index.commit(f"Add document: {doc_id} (v{metadata['version']})")

    def get_document(self, doc_id: str) -> str:
        """Get a document's content.
        
        Args:
            doc_id: Document identifier
            
        Returns:
            Document content including frontmatter
        """
        file_path = self._get_file_path(doc_id)
        if not file_path.exists():
            raise FileNotFoundError(f"Document {doc_id} not found")
        return file_path.read_text()

    def get_metadata(self, doc_id: str) -> Dict[str, Any]:
        """Get a document's metadata.
        
        Args:
            doc_id: Document identifier
            
        Returns:
            Document metadata from frontmatter
        """
        content = self.get_document(doc_id)
        metadata, _ = self._parse_frontmatter(content)
        return metadata

    def update_document(self, doc_id: str, content: str) -> None:
        """Update an existing document.
        
        Args:
            doc_id: Document identifier
            content: New document content with frontmatter
        """
        file_path = self._get_file_path(doc_id)
        if not file_path.exists():
            raise FileNotFoundError(f"Document {doc_id} not found")

        # Get old metadata
        old_metadata, _ = self._parse_frontmatter(file_path.read_text())
        
        # Validate new frontmatter
        new_metadata, _ = self._parse_frontmatter(content)
        self._validate_metadata(new_metadata)
        
        # Validate version increment
        old_version = tuple(map(int, old_metadata["version"].split(".")))
        new_version = tuple(map(int, new_metadata["version"].split(".")))
        if new_version <= old_version:
            raise ValueError("New version must be greater than current version")

        # Update topics
        # Remove from old topics
        for topic_name in old_metadata["topics"]:
            topic = self.topic_manager.get_topic(topic_name)
            if topic:
                topic.remove_document(doc_id)
                
        # Add to new topics
        for topic_name in new_metadata["topics"]:
            topic = self.topic_manager.get_topic(topic_name)
            if topic:
                topic.add_document(doc_id)
        self.topic_manager._save_topics()

        # Write updated content
        file_path.write_text(content)

        # Commit to git
        self.repo.index.add([str(file_path)])
        self.repo.index.commit(f"Update document: {doc_id} (v{new_metadata['version']})")

    def delete_document(self, doc_id: str) -> None:
        """Delete a document.
        
        Args:
            doc_id: Document identifier
        """
        file_path = self._get_file_path(doc_id)
        if not file_path.exists():
            raise FileNotFoundError(f"Document {doc_id} not found")
            
        # Get metadata to remove from topics
        metadata, _ = self._parse_frontmatter(file_path.read_text())
        
        # Remove from topics
        for topic_name in metadata["topics"]:
            topic = self.topic_manager.get_topic(topic_name)
            if topic:
                topic.remove_document(doc_id)
        self.topic_manager._save_topics()

        # Remove file
        file_path.unlink()

        # Commit to git
        self.repo.index.add([str(file_path)])
        self.repo.index.commit(f"Delete document: {doc_id} (v{metadata['version']})")

    def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents in the KB.
        
        Returns:
            List of documents with their metadata
        """
        documents = []
        for file_path in self.root_dir.glob("*.md"):
            doc_id = file_path.stem
            try:
                metadata = self.get_metadata(doc_id)
                documents.append({
                    "id": doc_id,
                    "metadata": metadata
                })
            except Exception:
                continue  # Skip invalid documents
        return documents

    def search_documents(
        self,
        tags: Optional[List[str]] = None,
        title_contains: Optional[str] = None,
        date_range: Optional[tuple[datetime, datetime]] = None,
        topics: Optional[List[str]] = None,
        version: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search documents by metadata criteria.
        
        Args:
            tags: List of tags to match (any)
            title_contains: Title substring to match
            date_range: Date range (start, end) to match
            topics: List of topics to match (any)
            version: Specific version to match
            
        Returns:
            List of matching documents with their metadata
        """
        results = []
        for doc in self.list_documents():
            metadata = doc["metadata"]
            
            # Check tags
            if tags and not any(tag in metadata.get("tags", []) for tag in tags):
                continue
                
            # Check title
            if title_contains and title_contains.lower() not in metadata["title"].lower():
                continue
                
            # Check date range
            if date_range:
                doc_date = datetime.strptime(metadata["date"], "%Y-%m-%d")
                if not (date_range[0] <= doc_date <= date_range[1]):
                    continue
                    
            # Check topics
            if topics and not any(topic in metadata.get("topics", []) for topic in topics):
                continue
                
            # Check version
            if version and metadata.get("version") != version:
                continue
                    
            results.append(doc)
            
        return results
        
    def get_document_history(self, doc_id: str) -> List[Dict[str, Any]]:
        """Get version history of a document.
        
        Args:
            doc_id: Document identifier
            
        Returns:
            List of commits with version information
        """
        file_path = self._get_file_path(doc_id)
        if not file_path.exists():
            raise FileNotFoundError(f"Document {doc_id} not found")
            
        history = []
        for commit in self.repo.iter_commits(paths=str(file_path)):
            # Extract version from commit message
            import re
            version_match = re.search(r"v(\d+\.\d+\.\d+)", commit.message)
            version = version_match.group(1) if version_match else "0.0.0"
            
            history.append({
                "commit_id": commit.hexsha,
                "version": version,
                "author": commit.author.name,
                "date": commit.authored_datetime,
                "message": commit.message
            })
            
        return history
        
    def get_document_version(self, doc_id: str, version: str) -> str:
        """Get a specific version of a document.
        
        Args:
            doc_id: Document identifier
            version: Version to retrieve
            
        Returns:
            Document content at specified version
        """
        history = self.get_document_history(doc_id)
        for entry in history:
            if entry["version"] == version:
                file_path = self._get_file_path(doc_id)
                return self.repo.git.show(f"{entry['commit_id']}:{file_path}")