"""Distill stage of the research pipeline."""
from typing import Dict, Any, List, Optional
import json
from src.utils.exceptions import APIError
from src.core.llm import create_llm_client
from src.core.models import Claim, Source, ValidationStatus

class DistillStage:
    """Distill stage for extracting claims from sources."""

    DISTILL_TEMPLATE = """Extract key claims from the following source content.
Each claim must be directly supported by evidence from the source.

Source Content:
{content}

Source URL: {url}
Source Type: {source_type}

Respond with ONLY a JSON array of claims in this format:
[
    {
        "content": "The specific claim statement",
        "evidence": "Direct quote or specific evidence from source",
        "confidence": 0.0-1.0
    }
]

Rules:
1. Each claim must have direct evidence from the source
2. Keep claims focused and specific
3. Use exact quotes for evidence where possible
4. Assign confidence based on evidence strength
5. Include only factual claims (no opinions)
6. Use proper JSON formatting"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Distill stage.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = config or {}
        self.llm_config = self.config.get("llm", {})
        self.stage_config = self.config.get("pipeline", {}).get("distill", {})
        
        # Create LLM client
        self.llm = create_llm_client(self.llm_config)
        
        # Get model configuration
        model_config = self.llm_config.get("models", {}).get("distill", {})
        self.model_name = model_config.get("name", self.llm_config.get("default_model"))
        self.temperature = model_config.get("temperature", 0.2)
        self.max_tokens = model_config.get("max_tokens", 2000)
        
        # Get stage configuration
        self.min_claims_per_source = self.stage_config.get("min_claims_per_source", 2)
        self.min_confidence = self.stage_config.get("min_confidence", 0.7)

    def _clean_json_content(self, content: str) -> str:
        """Clean and validate JSON content from LLM response.
        
        Args:
            content: Raw content from LLM
            
        Returns:
            Cleaned JSON string
        """
        # Remove markdown code block if present
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        
        content = content.strip()
        
        # Fix common JSON issues
        content = content.replace("'", '"')  # Replace single quotes
        content = content.replace('\n', ' ')  # Remove newlines
        content = ' '.join(content.split())  # Normalize whitespace
        
        return content

    def process(self, sources: List[Dict[str, Any]]) -> List[Claim]:
        """Process sources to extract claims.
        
        Args:
            sources: List of sources with content
        
        Returns:
            List of extracted claims
        """
        all_claims = []
        partial_extraction = False
        
        for source in sources:
            try:
                # Skip low relevance sources
                if source.get("relevance", 0) < self.min_confidence:
                    continue
                # Get source content
                content = source.get("content", "") or source.get("snippet", "")
                if not content and source.get("metadata", {}).get("description"):
                    content = source["metadata"]["description"]
                if not content.strip():
                    partial_extraction = True
                    continue
                # Generate claims using LLM
                prompt = self.DISTILL_TEMPLATE.format(
                    content=content,
                    url=source["url"],
                    source_type=source["type"]
                )
                messages = [
                    {
                        "role": "system",
                        "content": "You are a research claim extractor. Always respond with valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ]
                response = self.llm.complete(
                    messages,
                    model=self.model_name,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
                # Parse claims
                claims_json = self._clean_json_content(
                    response["choices"][0]["message"]["content"]
                )
                claims_data = json.loads(claims_json)
                # Convert to Claim objects
                source_obj = Source(
                    url=source["url"],
                    title=source["title"],
                    type=source["type"],
                    authority_score=source.get("relevance", 0.5),
                    peer_reviewed=False,  # Default to false
                    snippet=source.get("snippet")
                )
                for claim_data in claims_data:
                    if claim_data.get("confidence", 0) >= self.min_confidence:
                        claim = Claim(
                            content=claim_data["content"],
                            evidence=claim_data["evidence"],
                            source=source_obj,
                            validation_status=ValidationStatus.PENDING,
                            validation_score=claim_data.get("confidence")
                        )
                        all_claims.append(claim)
            except Exception as e:
                print(f"Error processing source {source.get('url')}: {str(e)}")
                partial_extraction = True
                continue
        if not all_claims:
            import warnings
            warnings.warn("[MVP DEMO] No claims extracted from any source. Please check source content or extraction logic.")
        elif partial_extraction:
            import warnings
            warnings.warn("[MVP DEMO] Partial extraction: Some sources had missing or empty content, or extraction failed. Proceeding with available claims.")
        return all_claims

    def validate_claims(self, claims: List[Claim]) -> bool:
        """Validate extracted claims.
        
        Args:
            claims: List of claims to validate
            
        Returns:
            True if valid, raises exception if invalid
        """
        if not claims:
            raise ValueError("No claims extracted")
            
        # Check minimum claims requirement
        if len(claims) < self.min_claims_per_source:
            raise ValueError(
                f"Insufficient claims extracted. Need at least {self.min_claims_per_source}"
            )
            
        # Validate each claim
        for claim in claims:
            if not claim.content.strip():
                raise ValueError("Empty claim content")
            if not claim.evidence.strip():
                raise ValueError("Empty claim evidence")
            if not claim.source:
                raise ValueError("Missing claim source")
                
        return True
