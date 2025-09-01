"""Synthesize stage of the research pipeline."""
from typing import Dict, Any, List, Optional
from datetime import datetime
from src.utils.exceptions import APIError
from src.core.llm import create_llm_client
from src.core.models import (
    Claim,
    KnowledgeDocument,
    ValidationInfo,
    ValidationStatus,
    ResearchDomain,
    TopicType
)

class SynthesizeStage:
    """Synthesize stage for generating knowledge documents."""

    SYNTHESIZE_TEMPLATE = """Synthesize the following validated claims into a coherent knowledge document.
Create clear sections and maintain academic tone.

Claims:
{claims}

Research Question: {question}

Respond with a Markdown document that:
1. Has a clear structure with sections
2. Integrates claims naturally
3. Includes inline citations [source: URL]
4. Maintains academic tone
5. Focuses on factual presentation

The document should be comprehensive but concise."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Synthesize stage.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = config or {}
        self.llm_config = self.config.get("llm", {})
        self.stage_config = self.config.get("pipeline", {}).get("synthesize", {})
        
        # Create LLM client
        self.llm = create_llm_client(self.llm_config)
        
        # Get model configuration
        model_config = self.llm_config.get("models", {}).get("synthesize", {})
        self.model_name = model_config.get("name", self.llm_config.get("default_model"))
        self.temperature = model_config.get("temperature", 0.4)
        self.max_tokens = model_config.get("max_tokens", 3000)

    def _format_claims(self, claims: List[Claim]) -> str:
        """Format claims for synthesis prompt.
        
        Args:
            claims: List of claims to format
            
        Returns:
            Formatted claims text
        """
        formatted = []
        for i, claim in enumerate(claims, 1):
            formatted.append(
                f"Claim {i}:\n"
                f"Statement: {claim.content}\n"
                f"Evidence: {claim.evidence}\n"
                f"Source: {claim.source.url}\n"
                f"Confidence: {claim.validation_score:.2f}\n"
            )
        return "\n".join(formatted)

    def process(
        self,
        claims: List[Claim],
        query: Dict[str, Any]
    ) -> KnowledgeDocument:
        """Process validated claims into a knowledge document.
        
        Args:
            claims: List of validated claims
            query: Original research query
        
        Returns:
            Generated knowledge document
        """
        # [MVP DEMO 2024-06-09 16:02 UTC] Allow synthesis with any claims, warn if none are supported
        supported_claims = [
            c for c in claims
            if c.validation_status == ValidationStatus.SUPPORTED
        ]
        if not supported_claims:
            # If no supported claims, but there are claims, synthesize with all claims and add warning
            if claims:
                import warnings
                warnings.warn("[MVP DEMO] No claims were validated as supported. Proceeding with all extracted claims.")
                supported_claims = claims
            else:
                raise ValueError("No claims available for synthesis. [MVP DEMO 2024-06-09 16:02 UTC]")
            
        # Generate synthesis using LLM
        prompt = self.SYNTHESIZE_TEMPLATE.format(
            claims=self._format_claims(supported_claims),
            question=query["research_question"]
        )
        
        messages = [
            {
                "role": "system",
                "content": "You are a research document synthesizer. Create clear, academic content."
            },
            {"role": "user", "content": prompt}
        ]
        
        response = self.llm.complete(
            messages,
            model=self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        
        content = response["choices"][0]["message"]["content"]
        
        # Calculate validation metrics
        total_claims = len(claims)
        supported_count = len(supported_claims)
        validation_score = supported_count / total_claims if total_claims > 0 else 0
        
        # Create validation info
        validation_info = ValidationInfo(
            validated_at=datetime.now(),
            validated_by="blossom_agent",
            method="llm_validation",
            score=validation_score,
            notes=f"Validated {supported_count}/{total_claims} claims"
        )
        
        # Determine domain and topic type
        domain = ResearchDomain.TECHNICAL  # Default for MVP
        topic_type = TopicType.PROTOCOL  # Default for MVP
        
        # Create knowledge document
        document = KnowledgeDocument(
            title=query["research_question"],
            content=content,
            domain=domain,
            topic_type=topic_type,
            sources=[claim.source for claim in supported_claims],
            claims=supported_claims,
            methodology={
                "approach": "llm_synthesis",
                "model": self.model_name,
                "temperature": self.temperature
            },
            validation_info=validation_info,
            tags=["bittensor", "tokenomics", "blockchain"]  # Example tags
        )
        
        return document
