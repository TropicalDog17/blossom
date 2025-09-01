"""Defining stage of the research pipeline."""
from typing import Dict, Any, List, Optional
import json
from src.utils.exceptions import APIError
from src.core.llm import create_llm_client

class DefineStage:
    """Define stage for structuring research queries."""

    def _get_query_template(self, num_questions: str) -> str:
        """Get the query template with configurable number of sub-questions."""
        return f"""Analyze the following research query and break it down into a structured format.
Focus on creating {num_questions} specific, answerable sub-questions and clear success criteria.
Keep the sub-questions very focused and specific.

Query: {{query}}

You must respond with a valid JSON object in the following format:
{{{{
    "research_question": "Main research question",
    "sub_questions": [
        "Specific sub-question 1",
        "Specific sub-question 2"
    ],
    "deliverable_type": "Type of deliverable (e.g., comprehensive_report, summary, analysis)",
    "success_criteria": "Clear criteria for successful research"
}}}}

Remember:
1. Use proper JSON formatting with double quotes
2. Ensure all fields are present
3. Make sub-questions specific and answerable ({num_questions} questions)
4. Include clear success criteria
5. Keep sub-questions focused and avoid splitting into too many aspects"""

    REFINE_TEMPLATE = """Refine the following research query structure based on the provided feedback.
Maintain the comprehensive nature while incorporating the feedback.

Current Query Structure:
{query_structure}

Feedback:
{feedback}

You must respond with a valid JSON object using the same format as the current structure.
Remember to use proper JSON formatting with double quotes."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Define stage.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = config or {}
        self.llm_config = self.config.get("llm", {})
        self.stage_config = self.config.get("pipeline", {}).get("define", {})
        
        # Create LLM client
        self.llm = create_llm_client(self.llm_config)
        
        # Get model configuration
        model_config = self.llm_config.get("models", {}).get("define", {})
        self.model_name = model_config.get("name", self.llm_config.get("default_model"))
        self.temperature = model_config.get("temperature", 0.3)
        self.max_tokens = model_config.get("max_tokens", 500)
        
        # Get sub-question configuration
        self.min_sub_questions = self.stage_config.get("min_sub_questions", 1)
        self.max_sub_questions = self.stage_config.get("max_sub_questions", 2)

    def _get_sub_questions_range_text(self) -> str:
        """Get the text describing the number of sub-questions to create."""
        if self.min_sub_questions == self.max_sub_questions:
            return str(self.min_sub_questions)
        else:
            return f"{self.min_sub_questions}-{self.max_sub_questions}"

    def _parse_json_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Parse JSON response from LLM.
        
        Args:
            response: Raw LLM response
            
        Returns:
            Parsed JSON object
        """
        try:
            content = response["choices"][0]["message"]["content"]
            # Clean up potential formatting issues
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content)
        except (KeyError, json.JSONDecodeError) as e:
            raise APIError(f"Failed to parse API response: {e}\nResponse: {response}")

    def process(self, query: str) -> Dict[str, Any]:
        """Process a raw query into structured format.
        
        Args:
            query: Raw research query
            
        Returns:
            Structured query with sub-questions and criteria
        """
        # Get the number of questions text for the prompt
        num_questions_text = self._get_sub_questions_range_text()
        
        # Generate structured query using LLM
        query_template = self._get_query_template(num_questions_text)
        prompt = query_template.format(query=query)
        
        messages = [
            {
                "role": "system",
                "content": "You are a research planning assistant. Always respond with valid JSON."
            },
            {"role": "user", "content": prompt}
        ]
        
        response = self.llm.complete(
            messages,
            model=self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            reasoning_enabled=True
        )
        
        structured_query = self._parse_json_response(response)
        
        # Validate structure
        if not self.validate_structure(structured_query):
            raise ValueError("Generated query structure is invalid")
            
        return structured_query

    def validate_structure(self, query: Dict[str, Any]) -> bool:
        """Validate query structure.
        
        Args:
            query: Query structure to validate
            
        Returns:
            True if valid, raises exception if invalid
        """
        required_fields = [
            "research_question",
            "sub_questions",
            "deliverable_type",
            "success_criteria"
        ]
        
        # Check required fields
        for field in required_fields:
            if field not in query:
                raise ValueError(f"Missing required field: {field}")
        
        # Check types
        if not isinstance(query["research_question"], str):
            raise TypeError("research_question must be a string")
            
        if not isinstance(query["sub_questions"], list):
            raise TypeError("sub_questions must be a list")
            
        if not all(isinstance(q, str) for q in query["sub_questions"]):
            raise TypeError("all sub_questions must be strings")
            
        if not isinstance(query["deliverable_type"], str):
            raise TypeError("deliverable_type must be a string")
            
        if not isinstance(query["success_criteria"], str):
            raise TypeError("success_criteria must be a string")
            
        # Check sub-questions constraints using configured values
        if len(query["sub_questions"]) < self.min_sub_questions:
            raise ValueError(
                f"At least {self.min_sub_questions} sub-questions required"
            )
        if len(query["sub_questions"]) > self.max_sub_questions:
            raise ValueError(
                f"Maximum {self.max_sub_questions} sub-questions allowed"
            )
            
        return True

    def refine(
        self,
        query: Dict[str, Any],
        feedback: str
    ) -> Dict[str, Any]:
        """Refine an existing query structure based on feedback.
        
        Args:
            query: Existing query structure
            feedback: Feedback for refinement
            
        Returns:
            Refined query structure
        """
        # Validate input query
        self.validate_structure(query)
        
        # Generate refined query
        prompt = self.REFINE_TEMPLATE.format(
            query_structure=json.dumps(query, indent=2),
            feedback=feedback
        )
        
        messages = [
            {
                "role": "system",
                "content": "You are a research planning assistant. Always respond with valid JSON."
            },
            {"role": "user", "content": prompt}
        ]
        
        response = self.llm.complete(
            messages,
            model=self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            reasoning_enabled=True
        )
        
        refined_query = self._parse_json_response(response)
        
        # Validate refined structure
        if not self.validate_structure(refined_query):
            raise ValueError("Refined query structure is invalid")
            
        return refined_query

    def expand_query(self, query: str) -> Dict[str, Any]:
        """Expand a simple query into a comprehensive structure.
        
        Args:
            query: Simple query to expand
            
        Returns:
            Expanded query structure
        """
        # Use higher temperature for more creative expansion
        original_temp = self.temperature
        self.temperature = 0.7
        
        try:
            expanded = self.process(query)
            
            # Ensure comprehensive coverage
            if len(expanded["sub_questions"]) < self.min_sub_questions:
                expanded = self.refine(
                    expanded,
                    f"Add more detailed sub-questions to reach at least {self.min_sub_questions} sub-questions covering different aspects"
                )
                
            return expanded
        finally:
            self.temperature = original_temp