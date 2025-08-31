"""Custom exceptions for Blossom."""

class BlossomError(Exception):
    """Base exception for all Blossom errors."""
    pass

class ConfigurationError(BlossomError):
    """Raised when there is a configuration error."""
    pass

class KBError(BlossomError):
    """Base exception for Knowledge Base errors."""
    pass

class DocumentNotFoundError(KBError):
    """Raised when a document is not found in the KB."""
    pass

class DocumentExistsError(KBError):
    """Raised when attempting to create a document that already exists."""
    pass

class InvalidDocumentError(KBError):
    """Raised when a document is invalid (e.g., missing required metadata)."""
    pass

class VectorStoreError(BlossomError):
    """Base exception for Vector Store errors."""
    pass

class EmbeddingError(VectorStoreError):
    """Raised when there is an error with embeddings."""
    pass

class PipelineError(BlossomError):
    """Base exception for Pipeline errors."""
    pass

class StageError(PipelineError):
    """Base exception for Pipeline Stage errors."""
    pass

class ValidationError(StageError):
    """Raised when validation fails in a pipeline stage."""
    pass

class APIError(BlossomError):
    """Base exception for API-related errors."""
    pass

class RateLimitError(APIError):
    """Raised when API rate limit is exceeded."""
    pass

class AuthenticationError(APIError):
    """Raised when API authentication fails."""
    pass

class SecurityError(BlossomError):
    """Base exception for security-related errors."""
    pass

class EncryptionError(SecurityError):
    """Raised when encryption/decryption fails."""
    pass

class AccessDeniedError(SecurityError):
    """Raised when access is denied."""
    pass
