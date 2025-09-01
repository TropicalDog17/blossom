"""Core data models for the research agent."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, HttpUrl


class ResearchDomain(str, Enum):
    """Research domains supported by the agent."""
    TECHNICAL = "technical"      # Technical analysis, protocols, architectures
    CRYPTO = "cryptocurrency"    # Blockchain, DeFi, tokenomics
    ECONOMIC = "economic"        # Market analysis, financial systems, economics


class TopicType(str, Enum):
    """Types of research topics."""
    PROTOCOL = "protocol"          # Technical protocols and standards
    ARCHITECTURE = "architecture"  # System design and architecture
    MECHANISM = "mechanism"        # Specific mechanisms or algorithms
    MARKET = "market"             # Market analysis and trends
    TOKENOMICS = "tokenomics"     # Token economics and incentives
    IMPLEMENTATION = "implementation"  # Technical implementations


class SourceType(str, Enum):
    """Types of research sources."""
    WHITEPAPER = "whitepaper"      # Whitepapers and technical papers
    DOCUMENTATION = "documentation" # Official documentation
    SPECIFICATION = "specification" # Technical specifications
    CODE = "code"                  # Source code repositories
    ANALYSIS = "analysis"          # Technical analysis and reviews
    RESEARCH = "research"          # Academic/industry research
    MARKET_DATA = "market_data"    # Market and economic data
    # Additional common web source types used by discovery pipeline
    ARTICLE = "article"
    BLOG = "blog"
    REFERENCE = "reference"
    JOURNAL = "journal"
    ACADEMIC = "academic"


class ValidationStatus(str, Enum):
    """Validation status for claims and sources."""
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    PENDING = "pending"
    NEEDS_REVIEW = "needs_review"


class Source(BaseModel):
    """A research source with metadata."""
    url: HttpUrl
    title: str
    type: SourceType
    publication_date: Optional[datetime]
    authority_score: float = Field(ge=0.0, le=1.0)
    peer_reviewed: bool
    accessed_date: datetime = Field(default_factory=datetime.now)
    snippet: Optional[str]
    
    class Config:
        frozen = True


class Claim(BaseModel):
    """A research claim with evidence."""
    content: str
    evidence: str
    source: Source
    validation_status: ValidationStatus = ValidationStatus.PENDING
    validation_score: Optional[float]
    validation_notes: Optional[str]


class ValidationInfo(BaseModel):
    """Validation information for a knowledge document."""
    validated_at: datetime
    validated_by: str
    method: str
    score: float = Field(ge=0.0, le=1.0)
    notes: Optional[str]


class ResearchQuery(BaseModel):
    """A structured research query."""
    question: str
    sub_questions: List[str]
    domain: ResearchDomain
    topic_type: TopicType
    context: Optional[str]
    success_criteria: Optional[str]


class KnowledgeDocument(BaseModel):
    """A knowledge document stored in the KB."""
    title: str
    content: str
    domain: ResearchDomain
    topic_type: TopicType
    sources: List[Source]
    claims: List[Claim]
    methodology: Dict[str, Any]
    validation_info: ValidationInfo
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    tags: List[str] = Field(default_factory=list)
    
    class Config:
        frozen = True
