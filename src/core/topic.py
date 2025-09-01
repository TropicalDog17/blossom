"""Topic management for knowledge base."""

from pathlib import Path
from typing import Dict, List, Any, Optional, Set
import yaml
from datetime import datetime

class Topic:
    """Topic node in the knowledge hierarchy."""
    
    def __init__(
        self,
        name: str,
        description: str = "",
        parent: Optional["Topic"] = None
    ):
        """Initialize a topic.
        
        Args:
            name: Topic name
            description: Topic description
            parent: Parent topic if any
        """
        self.name = name
        self.description = description
        self.parent = parent
        self.children: List[Topic] = []
        self.documents: List[str] = []  # Document IDs
        self.related_topics: Set[str] = set()  # Topic names
        
        if parent:
            parent.add_child(self)
            
    def add_child(self, child: "Topic") -> None:
        """Add a child topic.
        
        Args:
            child: Child topic to add
        """
        if child not in self.children:
            self.children.append(child)
            child.parent = self
            
    def remove_child(self, child: "Topic") -> None:
        """Remove a child topic.
        
        Args:
            child: Child topic to remove
        """
        if child in self.children:
            self.children.remove(child)
            child.parent = None
            
    def add_document(self, doc_id: str) -> None:
        """Add a document to this topic.
        
        Args:
            doc_id: Document ID to add
        """
        if doc_id not in self.documents:
            self.documents.append(doc_id)
            
    def remove_document(self, doc_id: str) -> None:
        """Remove a document from this topic.
        
        Args:
            doc_id: Document ID to remove
        """
        if doc_id in self.documents:
            self.documents.remove(doc_id)
            
    def add_related_topic(self, topic_name: str) -> None:
        """Add a related topic.
        
        Args:
            topic_name: Name of related topic
        """
        self.related_topics.add(topic_name)
        
    def remove_related_topic(self, topic_name: str) -> None:
        """Remove a related topic.
        
        Args:
            topic_name: Name of related topic
        """
        self.related_topics.discard(topic_name)
        
    def get_ancestors(self) -> List["Topic"]:
        """Get all ancestor topics.
        
        Returns:
            List of ancestor topics from root to parent
        """
        ancestors = []
        current = self.parent
        while current:
            ancestors.insert(0, current)
            current = current.parent
        return ancestors
        
    def get_descendants(self) -> List["Topic"]:
        """Get all descendant topics.
        
        Returns:
            List of all descendant topics
        """
        descendants = []
        for child in self.children:
            descendants.append(child)
            descendants.extend(child.get_descendants())
        return descendants
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert topic to dictionary representation.
        
        Returns:
            Dictionary with topic data
        """
        return {
            "name": self.name,
            "description": self.description,
            "documents": self.documents,
            "related_topics": list(self.related_topics),
            "children": [child.to_dict() for child in self.children]
        }
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any], parent: Optional["Topic"] = None) -> "Topic":
        """Create topic from dictionary representation.
        
        Args:
            data: Topic dictionary data
            parent: Parent topic if any
            
        Returns:
            Topic instance
        """
        topic = cls(
            name=data["name"],
            description=data.get("description", ""),
            parent=parent
        )
        topic.documents = data.get("documents", [])
        topic.related_topics = set(data.get("related_topics", []))
        
        for child_data in data.get("children", []):
            cls.from_dict(child_data, parent=topic)
            
        return topic

class TopicManager:
    """Manager for topic hierarchy."""
    
    def __init__(self, root_dir: Path):
        """Initialize topic manager.
        
        Args:
            root_dir: Root directory for topic data
        """
        self.root_dir = root_dir
        self.topics: Dict[str, Topic] = {}
        self.root_topics: List[Topic] = []
        
        # Load existing topics
        self._load_topics()
        
    def _load_topics(self) -> None:
        """Load topics from storage."""
        topics_file = self.root_dir / "topics.yaml"
        if topics_file.exists():
            data = yaml.safe_load(topics_file.read_text())
            for topic_data in data.get("topics", []):
                topic = Topic.from_dict(topic_data)
                self.add_topic(topic)
                
    def _save_topics(self) -> None:
        """Save topics to storage."""
        topics_file = self.root_dir / "topics.yaml"
        data = {
            "topics": [topic.to_dict() for topic in self.root_topics]
        }
        topics_file.write_text(yaml.dump(data))
        
    def add_topic(self, topic: Topic) -> None:
        """Add a topic to the hierarchy.
        
        Args:
            topic: Topic to add
        """
        if topic.name in self.topics:
            raise ValueError(f"Topic {topic.name} already exists")
            
        self.topics[topic.name] = topic
        if not topic.parent:
            self.root_topics.append(topic)
            
        self._save_topics()
        
    def get_topic(self, name: str) -> Optional[Topic]:
        """Get a topic by name.
        
        Args:
            name: Topic name
            
        Returns:
            Topic if found, None otherwise
        """
        return self.topics.get(name)
        
    def remove_topic(self, name: str) -> None:
        """Remove a topic and all its descendants.
        
        Args:
            name: Topic name
        """
        topic = self.get_topic(name)
        if not topic:
            return
            
        # Remove from parent
        if topic.parent:
            topic.parent.remove_child(topic)
        else:
            self.root_topics.remove(topic)
            
        # Remove all descendants
        for descendant in topic.get_descendants():
            self.topics.pop(descendant.name, None)
            
        # Remove topic itself
        self.topics.pop(name, None)
        
        self._save_topics()
        
    def move_topic(self, name: str, new_parent_name: Optional[str] = None) -> None:
        """Move a topic to a new parent.
        
        Args:
            name: Topic name
            new_parent_name: New parent topic name, None for root
        """
        topic = self.get_topic(name)
        if not topic:
            raise ValueError(f"Topic {name} not found")
            
        # Remove from old parent
        if topic.parent:
            topic.parent.remove_child(topic)
        elif topic in self.root_topics:
            self.root_topics.remove(topic)
            
        # Add to new parent
        if new_parent_name:
            new_parent = self.get_topic(new_parent_name)
            if not new_parent:
                raise ValueError(f"Parent topic {new_parent_name} not found")
            new_parent.add_child(topic)
        else:
            self.root_topics.append(topic)
            topic.parent = None
            
        self._save_topics()
        
    def get_topic_tree(self) -> List[Dict[str, Any]]:
        """Get the full topic hierarchy.
        
        Returns:
            List of root topics with their full tree structure
        """
        return [topic.to_dict() for topic in self.root_topics]
