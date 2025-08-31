"""Tests for the search functionality in the Discover stage."""
import pytest
from src.pipeline.discover import SearchClient

@pytest.fixture
def search_config():
    """Create a test search configuration."""
    return {
        "google": {
            "enabled": False,  # Disable Google search for tests
            "api_key_env": "TEST_GOOGLE_API_KEY",
            "cx_env": "TEST_GOOGLE_CX"
        },
        "duckduckgo": {
            "enabled": True
        }
    }

@pytest.fixture
def search_client(search_config):
    """Create a test SearchClient instance."""
    return SearchClient(search_config)

def test_search_client_initialization(search_client):
    """Test initialization of SearchClient."""
    assert search_client is not None
    assert search_client.ddg_enabled is True
    assert search_client.google_enabled is False
    assert search_client.ddg_client is not None

def test_ddg_search_basic(search_client):
    """Test basic DuckDuckGo search functionality."""
    query = "Python programming language"
    results = search_client.ddg_search(query, num_results=2)
    
    assert isinstance(results, list)
    assert len(results) > 0
    
    for result in results:
        assert "url" in result
        assert "title" in result
        assert "snippet" in result
        assert "source" in result
        assert result["source"] == "ddg"
        
        # Check that values are either strings or None
        assert isinstance(result["url"], (str, type(None)))
        assert isinstance(result["title"], (str, type(None)))
        assert isinstance(result["snippet"], (str, type(None)))
        
        # At least one of url, title, or snippet should be non-None
        assert any(result[key] is not None for key in ["url", "title", "snippet"])

def test_ddg_search_unicode(search_client):
    """Test DuckDuckGo search with Unicode characters."""
    query = "プログラミング Python"  # Japanese text
    results = search_client.ddg_search(query, num_results=2)
    
    assert isinstance(results, list)
    for result in results:
        assert isinstance(result["title"], str)
        assert isinstance(result["snippet"], str)

def test_ddg_search_special_chars(search_client):
    """Test DuckDuckGo search with special characters."""
    query = "C++ & Java programming"
    results = search_client.ddg_search(query, num_results=2)
    
    assert isinstance(results, list)
    for result in results:
        assert isinstance(result["title"], str)
        assert isinstance(result["snippet"], str)

def test_ddg_search_empty_query(search_client):
    """Test DuckDuckGo search with empty query."""
    results = search_client.ddg_search("", num_results=2)
    assert isinstance(results, list)
    assert len(results) == 0

def test_ddg_search_long_query(search_client):
    """Test DuckDuckGo search with a long query."""
    long_query = "What are the best practices for implementing microservices " * 5
    results = search_client.ddg_search(long_query, num_results=2)
    
    assert isinstance(results, list)
    for result in results:
        assert isinstance(result["title"], str)
        assert isinstance(result["snippet"], str)

def test_combined_search_ddg_only(search_client):
    """Test combined search when only DuckDuckGo is enabled."""
    query = "Python programming"
    results = search_client.search(query, num_results=2)
    
    assert isinstance(results, list)
    assert len(results) > 0
    assert all(r["source"] == "ddg" for r in results)

def test_search_deduplication(search_client):
    """Test deduplication in combined search results."""
    # Force some duplicate results by making multiple searches
    query = "Python programming"
    results1 = search_client.ddg_search(query, num_results=2)
    results2 = search_client.ddg_search(query, num_results=2)
    
    # Combine results manually to ensure duplicates
    combined = results1 + results2
    
    # Use the search method which should deduplicate
    final_results = search_client.search(query, num_results=4)
    
    # Check that we have no duplicate URLs
    urls = [r["url"] for r in final_results]
    assert len(urls) == len(set(urls))  # No duplicates
