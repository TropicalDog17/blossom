"""Configuration management and validation."""
from pathlib import Path
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field, validator
import yaml
from dotenv import load_dotenv

class CoreConfig(BaseModel):
    """Core component configuration."""
    
    class KBConfig(BaseModel):
        """Knowledge Base configuration."""
        root_dir: str = Field(..., description="Directory to store KB documents")
        file_extension: str = Field(".md", description="File extension for KB documents")
        frontmatter_required: bool = Field(True, description="Whether frontmatter is required")
        git_enabled: bool = Field(True, description="Whether to use Git for versioning")

    class VectorStoreConfig(BaseModel):
        """Vector Store configuration."""
        engine: str = Field("chroma", description="Vector store engine to use")
        embedding_model: str = Field(
            "text-embedding-3-small",
            description="Model to use for embeddings"
        )
        root_dir: str = Field(..., description="Directory to store vector database")
        similarity_threshold: float = Field(
            0.8,
            description="Minimum similarity threshold",
            ge=0.0,
            le=1.0
        )

    kb: KBConfig
    vector_store: VectorStoreConfig

class PipelineConfig(BaseModel):
    """Pipeline stage configuration."""
    
    class StageConfig(BaseModel):
        """Base configuration for pipeline stages."""
        model: str = Field(..., description="LLM model to use")
        temperature: float = Field(..., description="Model temperature", ge=0.0, le=1.0)
        max_tokens: int = Field(..., description="Maximum tokens for model output", gt=0)

    define: StageConfig
    discover: StageConfig
    distill: StageConfig
    validate: StageConfig
    synthesize: StageConfig

class APIConfig(BaseModel):
    """External API configuration."""
    
    class APICredentials(BaseModel):
        """API credential configuration."""
        enabled: bool = Field(False, description="Whether the API is enabled")
        api_key: Optional[str] = Field(None, description="API key if required")
        username: Optional[str] = Field(None, description="Username if required")
        password: Optional[str] = Field(None, description="Password if required")

    class APIEndpoint(BaseModel):
        """API endpoint configuration."""
        enabled: bool = Field(False, description="Whether the API is enabled")
        api_endpoint: Optional[str] = Field(None, description="API endpoint URL")

    academic: Dict[str, APICredentials]
    libraries: Dict[str, APICredentials]
    reference: Dict[str, APIEndpoint]

class MonitoringConfig(BaseModel):
    """Monitoring configuration."""
    
    class LoggingConfig(BaseModel):
        """Logging configuration."""
        level: str = Field("INFO", description="Logging level")
        file: str = Field(..., description="Log file path")
        format: str = Field(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            description="Log format string"
        )

    class MetricsConfig(BaseModel):
        """Metrics collection configuration."""
        enabled: bool = Field(True, description="Whether metrics collection is enabled")
        collection_interval: int = Field(
            60,
            description="Metrics collection interval in seconds",
            gt=0
        )

    class AlertsConfig(BaseModel):
        """Alerting configuration."""
        enabled: bool = Field(True, description="Whether alerting is enabled")
        error_threshold: int = Field(
            5,
            description="Error threshold per minute",
            gt=0
        )

    logging: LoggingConfig
    metrics: MetricsConfig
    alerts: AlertsConfig

class SecurityConfig(BaseModel):
    """Security configuration."""
    
    class EncryptionConfig(BaseModel):
        """Encryption configuration."""
        enabled: bool = Field(True, description="Whether encryption is enabled")
        method: str = Field("fernet", description="Encryption method")
        key_file: str = Field(".env", description="File containing encryption keys")

    class RateLimitingConfig(BaseModel):
        """Rate limiting configuration."""
        enabled: bool = Field(True, description="Whether rate limiting is enabled")
        max_requests: int = Field(
            100,
            description="Maximum requests per minute",
            gt=0
        )

    class AccessControlConfig(BaseModel):
        """Access control configuration."""
        enabled: bool = Field(False, description="Whether access control is enabled")
        auth_method: str = Field("none", description="Authentication method")

    api_key_encryption: EncryptionConfig
    rate_limiting: RateLimitingConfig
    access_control: AccessControlConfig

class BlossomConfig(BaseModel):
    """Root configuration model."""
    core: CoreConfig
    pipeline: PipelineConfig
    apis: APIConfig
    monitoring: MonitoringConfig
    security: SecurityConfig

    @validator("core")
    def validate_paths(cls, v):
        """Validate that paths exist or can be created."""
        # KB root directory
        kb_path = Path(v.kb.root_dir)
        kb_path.mkdir(parents=True, exist_ok=True)
        
        # Vector store directory
        vs_path = Path(v.vector_store.root_dir)
        vs_path.mkdir(parents=True, exist_ok=True)
        
        return v

def load_config(config_path: Optional[Path] = None) -> BlossomConfig:
    """Load and validate configuration.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Validated configuration object
    """
    # Load environment variables
    load_dotenv()
    
    # Load configuration file
    if config_path is None:
        config_path = Path("config/default.yaml")
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path) as f:
        config_dict = yaml.safe_load(f)
    
    # Validate configuration
    return BlossomConfig(**config_dict)
