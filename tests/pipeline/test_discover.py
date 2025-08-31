"""Tests for the Discover stage of the research pipeline."""
import pytest
from typing import Dict, Any
from src.pipeline.discover import DiscoverStage
from tests.fixtures.sample_data import SAMPLE_QUERY

class TestDiscoverStage:
    """Test suite for DiscoverStage class."""

    @pytest.fixture
    def discover_stage(self):
        """Create a test DiscoverStage instance."""
        return DiscoverStage()

    def test_discover_stage_initialization(self, discover_stage):
        """Test initialization of the Discover stage."""
        assert discover_stage is not None
        assert discover_stage.model_name == "gpt-4o-mini"  # Default model
        assert discover_stage.min_sources_per_question == 3

    def test_process_query(self, discover_stage):
        """Test processing a structured query to find sources."""
        result = discover_stage.process(SAMPLE_QUERY)
        
        # Check structure
        assert isinstance(result, dict)
        assert "sources" in result
        assert isinstance(result["sources"], list)
        
        # Check source requirements
        sources = result["sources"]
        assert len(sources) >= len(SAMPLE_QUERY["sub_questions"]) * discover_stage.min_sources_per_question
        
        # Check source metadata
        for source in sources:
            assert "url" in source
            assert "title" in source
            assert "type" in source
            assert "relevance" in source
            assert "sub_questions" in source
            assert isinstance(source["sub_questions"], list)

    def test_source_validation(self, discover_stage):
        """Test validation of discovered sources."""
        test_sources = [
            {
                "url": "https://example.com/valid",
                "title": "Valid Source",
                "type": "academic",
                "relevance": 0.9,
                "sub_questions": [0, 1]
            },
            {
                "url": "invalid-url",  # Invalid URL
                "title": "Invalid Source",
                "type": "unknown",
                "relevance": 1.1,  # Invalid relevance score
                "sub_questions": []
            }
        ]
        
        # Valid source
        assert discover_stage.validate_source(test_sources[0]) is True
        
        # Invalid source
        with pytest.raises(ValueError):
            discover_stage.validate_source(test_sources[1])

    def test_source_deduplication(self, discover_stage):
        """Test deduplication of discovered sources."""
        duplicate_sources = [
            {
                "url": "https://example.com/source1",
                "title": "Source 1",
                "type": "academic",
                "relevance": 0.9,
                "sub_questions": [0]
            },
            {
                "url": "https://example.com/source1",  # Duplicate URL
                "title": "Source 1 - Different Title",
                "type": "academic",
                "relevance": 0.8,
                "sub_questions": [1]
            }
        ]
        
        deduplicated = discover_stage.deduplicate_sources(duplicate_sources)
        assert len(deduplicated) == 1
        # Should keep the higher relevance version
        assert deduplicated[0]["relevance"] == 0.9

    def test_source_ranking(self, discover_stage):
        """Test ranking of discovered sources."""
        sources = [
            {
                "url": "https://example.com/1",
                "title": "Source 1",
                "type": "academic",
                "relevance": 0.7,
                "sub_questions": [0]
            },
            {
                "url": "https://example.com/2",
                "title": "Source 2",
                "type": "academic",
                "relevance": 0.9,
                "sub_questions": [0]
            }
        ]
        
        ranked = discover_stage.rank_sources(sources)
        assert ranked[0]["relevance"] > ranked[1]["relevance"]

    def test_source_coverage(self, discover_stage):
        """Test source coverage analysis."""
        query = SAMPLE_QUERY.copy()
        result = discover_stage.process(query)
        
        coverage = discover_stage.analyze_coverage(result["sources"], query)
        
        assert isinstance(coverage, dict)
        assert "total_sources" in coverage
        assert "coverage_by_question" in coverage
        assert "gaps" in coverage
        
        # Check minimum coverage
        assert coverage["total_sources"] >= len(query["sub_questions"]) * discover_stage.min_sources_per_question

    def test_source_type_distribution(self, discover_stage):
        """Test distribution of source types."""
        result = discover_stage.process(SAMPLE_QUERY)
        
        # Count source types
        type_counts = {}
        for source in result["sources"]:
            type_counts[source["type"]] = type_counts.get(source["type"], 0) + 1
            
        # Should have a mix of source types
        assert len(type_counts) >= 2  # At least 2 different types
        
        # Academic sources should be present for research queries
        assert "academic" in type_counts
        
    def test_custom_source_requirements(self):
        """Test customizing source requirements."""
        custom_config = {
            "min_sources_per_question": 5,
            "required_source_types": ["academic", "journal"],
            "min_relevance_score": 0.8
        }
        
        stage = DiscoverStage(config=custom_config)
        result = stage.process(SAMPLE_QUERY)
        
        # Check minimum sources
        assert len(result["sources"]) >= len(SAMPLE_QUERY["sub_questions"]) * custom_config["min_sources_per_question"]
        
        # Check source types
        source_types = {s["type"] for s in result["sources"]}
        assert all(t in source_types for t in custom_config["required_source_types"])
        
        # Check relevance scores
        assert all(s["relevance"] >= custom_config["min_relevance_score"] for s in result["sources"])