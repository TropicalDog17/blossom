"""Tests for the Define stage of the research pipeline."""
import pytest
from typing import Dict, Any
from src.pipeline.define import DefineStage
from tests.fixtures.sample_data import SAMPLE_QUERY

class TestDefineStage:
    """Test suite for DefineStage class."""

    @pytest.fixture
    def define_stage(self):
        """Create a test DefineStage instance."""
        return DefineStage()

    def test_define_stage_initialization(self, define_stage):
        """Test initialization of the Define stage."""
        assert define_stage is not None
        assert define_stage.model_name == "gpt-4o-mini"  # Default model

    def test_process_query(self, define_stage):
        """Test processing a raw query into structured format."""
        raw_query = "What is the impact of AI on healthcare?"
        
        result = define_stage.process(raw_query)
        
        # Check structure
        assert isinstance(result, dict)
        assert "research_question" in result
        assert "sub_questions" in result
        assert "deliverable_type" in result
        assert "success_criteria" in result
        
        # Check content
        assert result["research_question"] == raw_query
        assert isinstance(result["sub_questions"], list)
        assert len(result["sub_questions"]) >= 2  # Should generate multiple sub-questions
        assert all(isinstance(q, str) for q in result["sub_questions"])

    def test_validate_query_structure(self, define_stage):
        """Test validation of query structure."""
        # Valid query structure
        valid_query = SAMPLE_QUERY.copy()
        assert define_stage.validate_structure(valid_query) is True
        
        # Invalid query - missing required field
        invalid_query = valid_query.copy()
        del invalid_query["success_criteria"]
        with pytest.raises(ValueError):
            define_stage.validate_structure(invalid_query)
        
        # Invalid query - wrong type
        invalid_query = valid_query.copy()
        invalid_query["sub_questions"] = "not a list"
        with pytest.raises(TypeError):
            define_stage.validate_structure(invalid_query)

    def test_refine_query(self, define_stage):
        """Test refining an existing query structure."""
        initial_query = SAMPLE_QUERY.copy()
        feedback = "Focus more on ethical implications"
        
        refined_query = define_stage.refine(initial_query, feedback)
        
        # Should maintain structure while incorporating feedback
        assert define_stage.validate_structure(refined_query)
        assert any("ethic" in q.lower() for q in refined_query["sub_questions"])
        
    def test_custom_model_configuration(self):
        """Test configuring custom model settings."""
        custom_config = {
            "model": "gpt-4o",
            "temperature": 0.5,
            "max_tokens": 1000
        }
        
        stage = DefineStage(config=custom_config)
        
        assert stage.model_name == "gpt-4o"
        assert stage.temperature == 0.5
        assert stage.max_tokens == 1000

    def test_query_expansion(self, define_stage):
        """Test expanding a simple query into detailed structure."""
        simple_query = "Explain blockchain technology"
        
        result = define_stage.process(simple_query)
        
        # Check for comprehensive coverage
        sub_questions = result["sub_questions"]
        topics = ["technology", "applications", "benefits", "challenges"]
        assert any(any(topic.lower() in q.lower() for q in sub_questions) 
                  for topic in topics)
        
        # Check success criteria includes multiple aspects
        assert "sources" in result["success_criteria"].lower()
        assert "comprehensive" in result["success_criteria"].lower()