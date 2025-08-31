"""Test script for research functionality."""
import os
import pytest
from src.pipeline.discover import SearchClient, DiscoverStage

def test_search_client_with_research_query():
    """Test search client with a specific research query."""
    # Test configuration
    config = {
        "google": {
            "enabled": False,  # Disable Google search for testing
            "api_key_env": "TEST_GOOGLE_API_KEY",
            "cx_env": "TEST_GOOGLE_CX"
        },
        "duckduckgo": {
            "enabled": True
        }
    }
    
    # Initialize search client
    search_client = SearchClient(config)
    
    # Test query
    query = "What are the current best practices and emerging patterns in microservices architecture?"
    results = search_client.search(query, num_results=5)
    
    # Validate results
    assert isinstance(results, list)
    assert len(results) > 0
    
    for result in results:
        assert "url" in result
        assert "title" in result
        assert "snippet" in result
        assert "source" in result
        assert result["source"] == "ddg"
        
        # Values should be either strings or None
        assert isinstance(result["url"], (str, type(None)))
        assert isinstance(result["title"], (str, type(None)))
        assert isinstance(result["snippet"], (str, type(None)))
        
        # At least one of url, title, or snippet should be non-None
        assert any(result[key] is not None for key in ["url", "title", "snippet"])

def test_discover_stage_with_research_query():
    """Test discover stage with a specific research query."""
    # Test configuration
    config = {
        "search": {
            "google": {
                "enabled": False
            },
            "duckduckgo": {
                "enabled": True
            }
        },
        "pipeline": {
            "discover": {
                "min_sources_per_question": 3,
                "required_source_types": ["academic", "journal", "reference", "blog"],
                "min_relevance_score": 0.7
            }
        },
        "llm": {
            "provider": "openrouter",
            "api_key_env": "OPENROUTER_API_KEY",
            "default_model": "deepseek/deepseek-chat-v3.1:free",
            "models": {
                "discover": {
                    "name": "deepseek/deepseek-chat-v3.1:free",
                    "temperature": 0.3,
                    "max_tokens": 1000,
                    "reasoning_enabled": True
                }
            }
        }
    }
    
    # Initialize discover stage
    discover_stage = DiscoverStage(config)
    
    # Test query
    query = {
        "research_question": "What are the current best practices and emerging patterns in microservices architecture?",
        "sub_questions": [
            "What are the key components and architectural patterns of modern service mesh implementations?",
            "How do service meshes handle service discovery and load balancing?",
            "What are the best practices for implementing distributed tracing in microservices?"
        ],
        "deliverable_type": "comprehensive_report",
        "success_criteria": "Cover all sub-questions with reliable sources"
    }
    
    # Process query
    result = discover_stage.process(query)
    
    # Validate result structure
    assert isinstance(result, dict)
    assert "sources" in result
    assert "coverage" in result
    
    # Validate sources
    sources = result["sources"]
    assert isinstance(sources, list)
    assert len(sources) > 0
    
    for source in sources:
        assert "url" in source
        assert "title" in source
        assert "type" in source
        assert "relevance" in source
        assert "sub_questions" in source
        assert isinstance(source["sub_questions"], list)
        assert source["type"] in config["pipeline"]["discover"]["required_source_types"]
        assert 0 <= source["relevance"] <= 1
    
    # Validate coverage
    coverage = result["coverage"]
    assert "total_sources" in coverage
    assert "coverage_by_question" in coverage
    assert "gaps" in coverage
    assert coverage["total_sources"] == len(sources)

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
