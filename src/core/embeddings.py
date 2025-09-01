"""Embedding models for text vectorization."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Type
from sentence_transformers import SentenceTransformer

class BaseEmbeddingModel(ABC):
    """Base class for embedding models."""

    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a text string.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        pass

    @abstractmethod
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts.
        
        Args:
            texts: List of input texts
            
        Returns:
            List of embedding vectors
        """
        pass

class SentenceTransformerModel(BaseEmbeddingModel):
    """Sentence Transformer based embedding model."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """Initialize the model.
        
        Args:
            model_name: Name of the sentence-transformers model to use
        """
        self.model = SentenceTransformer(model_name)
        
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a text string.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        embedding = self.model.encode(text, convert_to_tensor=False)
        return embedding.tolist()
        
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts.
        
        Args:
            texts: List of input texts
            
        Returns:
            List of embedding vectors
        """
        embeddings = self.model.encode(texts, convert_to_tensor=False)
        return embeddings.tolist()

class EmbeddingModelFactory:
    """Factory for creating embedding models."""
    
    _models: Dict[str, Type[BaseEmbeddingModel]] = {
        "sentence-transformer": SentenceTransformerModel
    }
    
    @classmethod
    def get_model(cls, model_type: str, **kwargs) -> BaseEmbeddingModel:
        """Get an embedding model instance.
        
        Args:
            model_type: Type of model to create
            **kwargs: Additional arguments for model initialization
            
        Returns:
            Embedding model instance
            
        Raises:
            ValueError: If model_type is not supported
        """
        if model_type not in cls._models:
            raise ValueError(f"Unsupported model type: {model_type}")
            
        model_class = cls._models[model_type]
        return model_class(**kwargs)
        
    @classmethod
    def register_model(cls, name: str, model_class: Type[BaseEmbeddingModel]) -> None:
        """Register a new model type.
        
        Args:
            name: Name for the model type
            model_class: Model class to register
        """
        cls._models[name] = model_class
