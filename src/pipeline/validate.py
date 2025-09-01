"""Validate stage of the research pipeline."""
from typing import Dict, Any, List, Optional
import numpy as np
import json
from src.utils.exceptions import APIError
from src.core.llm import create_llm_client
from src.core.models import Claim, ValidationStatus

class ValidateStage:
    """Validate stage for verifying extracted claims."""

    VALIDATE_TEMPLATE = """Validate the following claim against its evidence.
Determine if the claim is fully supported by the evidence.

Claim: {claim}

Evidence: {evidence}

Source: {source_url}

Respond with ONLY a JSON object in this format:
{
    "is_supported": true/false,
    "confidence": 0.0-1.0,
    "reasoning": "Brief explanation of validation decision"
}

Rules:
1. Claim must be fully supported by evidence
2. Evidence must be specific and verifiable
3. No assumptions beyond evidence
4. Consider source credibility
5. Use proper JSON formatting"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Validate stage.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = config or {}
        self.llm_config = self.config.get("llm", {})
        self.stage_config = self.config.get("pipeline", {}).get("validate", {})
        
        # Create LLM client
        self.llm = create_llm_client(self.llm_config)
        
        # Get model configuration
        model_config = self.llm_config.get("models", {}).get("validate", {})
        self.model_name = model_config.get("name", self.llm_config.get("default_model"))
        self.temperature = model_config.get("temperature", 0.1)
        self.max_tokens = model_config.get("max_tokens", 1000)
        
        # Get stage configuration
        self.similarity_threshold = self.stage_config.get("similarity_threshold", 0.5)
        self.confidence_threshold = self.stage_config.get("confidence_threshold", 0.5)

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity between two texts.
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score between 0 and 1
        """
        # TODO: Implement proper embedding-based similarity
        # For MVP, use simple word overlap
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
            
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)

    def process(self, claims: List[Claim]) -> List[Claim]:
        """Process claims to validate them.
        
        Args:
            claims: List of claims to validate
            
        Returns:
            List of validated claims
        """
        validated_claims = []
        
        for claim in claims:
            try:
                # Calculate similarity between claim and evidence
                similarity = self._calculate_similarity(
                    claim.content,
                    claim.evidence
                )
                
                # Skip validation if similarity is too low
                if similarity < self.similarity_threshold:
                    claim.validation_status = ValidationStatus.UNSUPPORTED
                    claim.validation_score = similarity
                    validated_claims.append(claim)
                    continue
                
                # Generate validation using LLM
                prompt = self.VALIDATE_TEMPLATE.format(
                    claim=claim.content,
                    evidence=claim.evidence,
                    source_url=claim.source.url
                )
                
                messages = [
                    {
                        "role": "system",
                        "content": "You are a research claim validator. Always respond with valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ]
                
                response = self.llm.complete(
                    messages,
                    model=self.model_name,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
                
                # Parse validation result safely as JSON
                raw_content = response["choices"][0]["message"]["content"]
                content = raw_content.strip()
                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]
                validation = json.loads(content)
                
                # Update claim validation
                if validation["is_supported"] and validation["confidence"] >= self.confidence_threshold:
                    claim.validation_status = ValidationStatus.SUPPORTED
                else:
                    claim.validation_status = ValidationStatus.UNSUPPORTED
                    
                claim.validation_score = validation["confidence"]
                claim.validation_notes = validation["reasoning"]
                
                validated_claims.append(claim)
                
            except Exception as e:
                print(f"Error validating claim: {str(e)}")
                claim.validation_status = ValidationStatus.NEEDS_REVIEW
                validated_claims.append(claim)
                
        return validated_claims

    def analyze_results(self, claims: List[Claim]) -> Dict[str, Any]:
        """Analyze validation results.
        
        Args:
            claims: List of validated claims
            
        Returns:
            Validation statistics
        """
        total = len(claims)
        if not total:
            return {
                "total_claims": 0,
                "supported_claims": 0,
                "unsupported_claims": 0,
                "needs_review": 0,
                "average_confidence": 0.0
            }
            
        supported = sum(1 for c in claims if c.validation_status == ValidationStatus.SUPPORTED)
        unsupported = sum(1 for c in claims if c.validation_status == ValidationStatus.UNSUPPORTED)
        needs_review = sum(1 for c in claims if c.validation_status == ValidationStatus.NEEDS_REVIEW)
        
        confidences = [c.validation_score for c in claims if c.validation_score is not None]
        avg_confidence = float(np.mean(confidences)) if confidences else 0.0
        
        return {
            "total_claims": total,
            "supported_claims": supported,
            "unsupported_claims": unsupported,
            "needs_review": needs_review,
            "average_confidence": avg_confidence
        }
