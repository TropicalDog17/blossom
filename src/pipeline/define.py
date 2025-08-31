"""Query definition stage of the research pipeline."""

from typing import Dict, List, Optional
from llama_index.llms import OpenAI
from llama_index.prompts import PromptTemplate

from ..core.models import ResearchQuery, ResearchDomain, TopicType

# Prompt templates
DOMAIN_ANALYSIS_PROMPT = PromptTemplate(
    """Given the research query, determine the most appropriate domain and topic type.
    Consider the following domains:
    - Technical: Protocols, architectures, implementations, and technical specifications
    - Cryptocurrency: Blockchain systems, DeFi protocols, tokenomics, and crypto mechanisms
    - Economic: Market analysis, financial systems, economic models, and trends

    And these topic types:
    - Protocol: Technical protocols and standards
    - Architecture: System design and architecture
    - Mechanism: Specific mechanisms or algorithms
    - Market: Market analysis and trends
    - Tokenomics: Token economics and incentives
    - Implementation: Technical implementations

    Query: {query}

    Respond in JSON format:
    {
        "domain": "domain_name",
        "topic_type": "type_name",
        "reasoning": "explanation"
    }
    """
)

SUB_QUESTION_PROMPT = PromptTemplate(
    """Break down this research query into specific sub-questions that will help structure the research.
    Each sub-question should:
    - Focus on a specific aspect of the main query
    - Be answerable through research
    - Help build toward a complete understanding

    Main query: {query}
    Domain: {domain}
    Topic type: {topic_type}

    Respond in JSON format:
    {
        "sub_questions": [
            {
                "question": "specific question",
                "purpose": "how this helps answer the main query"
            }
        ],
        "success_criteria": "what constitutes a complete answer"
    }
    """
)


class QueryDefiner:
    """Handles the definition and structuring of research queries."""

    def __init__(
        self,
        model_name: str = "gpt-4",
        temperature: float = 0.2
    ):
        """Initialize the query definer.
        
        Args:
            model_name: Name of the LLM to use
            temperature: Temperature for LLM sampling
        """
        self.llm = OpenAI(
            model=model_name,
            temperature=temperature
        )

    def analyze_domain(self, query: str) -> Dict[str, str]:
        """Analyze the query to determine domain and topic type.
        
        Args:
            query: Raw research query
            
        Returns:
            Dict with domain, topic_type, and reasoning
        """
        response = self.llm.complete(
            DOMAIN_ANALYSIS_PROMPT.format(query=query)
        )
        return response.json()

    def generate_sub_questions(
        self,
        query: str,
        domain: str,
        topic_type: str
    ) -> Dict[str, List[Dict[str, str]]]:
        """Generate sub-questions for the research query.
        
        Args:
            query: Main research query
            domain: Research domain
            topic_type: Type of research topic
            
        Returns:
            Dict with sub_questions and success_criteria
        """
        response = self.llm.complete(
            SUB_QUESTION_PROMPT.format(
                query=query,
                domain=domain,
                topic_type=topic_type
            )
        )
        return response.json()

    def define_query(
        self,
        raw_query: str,
        context: Optional[str] = None
    ) -> ResearchQuery:
        """Define and structure a research query.
        
        Args:
            raw_query: Raw query string
            context: Optional context for the query
            
        Returns:
            Structured research query
        """
        # Analyze domain and topic type
        analysis = self.analyze_domain(raw_query)
        
        # Generate sub-questions
        sub_q_data = self.generate_sub_questions(
            raw_query,
            analysis["domain"],
            analysis["topic_type"]
        )
        
        # Create structured query
        return ResearchQuery(
            question=raw_query,
            sub_questions=[sq["question"] for sq in sub_q_data["sub_questions"]],
            domain=ResearchDomain(analysis["domain"]),
            topic_type=TopicType(analysis["topic_type"]),
            context=context,
            success_criteria=sub_q_data["success_criteria"]
        )

    def validate_query(self, query: ResearchQuery) -> bool:
        """Validate a structured query.
        
        Args:
            query: Research query to validate
            
        Returns:
            True if query is valid, False otherwise
        """
        # Check for minimum sub-questions
        if len(query.sub_questions) < 2:
            return False
            
        # Ensure sub-questions are distinct
        if len(set(query.sub_questions)) != len(query.sub_questions):
            return False
            
        # Validate success criteria
        if not query.success_criteria:
            return False
            
        return True
