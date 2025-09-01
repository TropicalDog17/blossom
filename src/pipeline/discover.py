"""Discover stage of the research pipeline - Optimized for Performance."""
from typing import Dict, Any, List, Optional, Union
from urllib.parse import urlparse, quote_plus
import requests
from bs4 import BeautifulSoup, SoupStrainer
from ddgs import DDGS
from src.utils.exceptions import APIError
from src.core.llm import create_llm_client
from src.core.cross_relevance import fast_keyword_cross_relevance, llm_cross_relevance, semantic_cross_relevance
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import time

class SearchClient:
    """Client for performing web searches using various providers."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize search client.
        
        Args:
            config: Search configuration containing API keys and settings
        """
        self.config = config
        
        # Get API keys from environment variables specified in config
        import os
        google_config = config.get("google", {})
        self.google_api_key = os.getenv(google_config.get("api_key_env", "GOOGLE_SEARCH_API_KEY"))
        self.google_cx = os.getenv(google_config.get("cx_env", "GOOGLE_SEARCH_CX"))
        self.google_enabled = google_config.get("enabled", False)
        
        # Initialize DuckDuckGo client if enabled
        ddg_config = config.get("duckduckgo", {})
        self.ddg_enabled = ddg_config.get("enabled", True)
        self.ddg_client = DDGS() if self.ddg_enabled else None
        
        # Add caching
        self._search_cache = {}
        
    def _get_cache_key(self, query: str, num_results: int) -> str:
        """Generate cache key for search results."""
        return hashlib.md5(f"{query}_{num_results}".encode()).hexdigest()
        
    def google_search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform Google Custom Search with caching.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            List of search results
        """
        # Check cache first
        cache_key = f"google_{self._get_cache_key(query, num_results)}"
        if cache_key in self._search_cache:
            print(f"Using cached Google results for: {query[:50]}...")
            return self._search_cache[cache_key]
            
        if not (self.google_api_key and self.google_cx):
            return []
            
        results = []
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                "key": self.google_api_key,
                "cx": self.google_cx,
                "q": query,
                "num": min(num_results, 10)
            }
            
            response = requests.get(url, params=params, timeout=5)  # Add timeout
            response.raise_for_status()
            data = response.json()
            
            if "items" in data:
                for item in data["items"]:
                    results.append({
                        "url": item.get("link"),
                        "title": item.get("title"),
                        "snippet": item.get("snippet"),
                        "source": "google"
                    })
                    
            # Cache results
            self._search_cache[cache_key] = results
                    
        except Exception as e:
            print(f"Google search error: {str(e)}")
            
        return results
        
    def ddg_search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform DuckDuckGo search with caching.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            List of search results
        """
        # Check cache first
        cache_key = f"ddg_{self._get_cache_key(query, num_results)}"
        if cache_key in self._search_cache:
            print(f"Using cached DDG results for: {query[:50]}...")
            return self._search_cache[cache_key]
            
        results = []
        try:
            print(f"DEBUG: Performing DDG search for: {query[:50]}...")
            start_time = time.time()
            
            # Use timeout wrapper for DDG search
            ddg_results = list(self.ddg_client.text(
                query,
                max_results=num_results
            ))
            
            end_time = time.time()
            print(f"DEBUG: DDG search took {end_time - start_time:.2f} seconds")
            print(f"DEBUG: Got {len(ddg_results)} raw results")
            
            for result in ddg_results:
                if isinstance(result, dict):
                    url = result.get("href")
                    if url:
                        results.append({
                            "url": url,
                            "title": result.get("title"),
                            "snippet": result.get("body"),
                            "source": "ddg"
                        })
                        
            # Cache results
            self._search_cache[cache_key] = results
                
        except Exception as e:
            print(f"DuckDuckGo search error: {str(e)}")
            
        return results
        
    def search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform search using available providers with optimizations.
        
        Args:
            query: Search query
            num_results: Number of results per provider
            
        Returns:
            Combined and deduplicated search results
        """
        all_results = []
        
        # Get trusted domains and relevant keywords from config
        discover_config = self.config.get("discover", {})
        trusted_domains = discover_config.get("trusted_domains", [])
        relevant_keywords = discover_config.get("relevant_keywords", [])

        # Simplified search strategy - prioritize general search over specialized queries
        # This reduces the number of API calls significantly
        
        # Try general search first (most reliable)
        if self.ddg_enabled:
            ddg_results = self.ddg_search(query, num_results)
            all_results.extend(ddg_results)

        # Only use Google if DDG didn't return enough results
        if self.google_enabled and len(all_results) < num_results // 2 and self.google_api_key and self.google_cx:
            remaining_results = num_results - len(all_results)
            google_results = self.google_search(query, remaining_results)
            all_results.extend(google_results)

        # Fast filtering using set operations
        if trusted_domains or relevant_keywords:
            trusted_set = set(domain.lower() for domain in trusted_domains)
            keyword_set = set(keyword.lower() for keyword in relevant_keywords)
            
            filtered_results = []
            for result in all_results:
                url_lower = result["url"].lower()
                text_lower = (result.get("title", "") + " " + result.get("snippet", "")).lower()
                
                # Fast domain check
                if any(domain in url_lower for domain in trusted_set):
                    filtered_results.append(result)
                    continue
                    
                # Fast keyword check
                if any(keyword in text_lower for keyword in keyword_set):
                    filtered_results.append(result)
                    
            all_results = filtered_results

        # Fast deduplication using sets
        seen_urls = set()
        unique_results = []
        for result in all_results:
            url = result["url"]
            if url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
                
        return unique_results[:num_results]

class DiscoverStage:
    """Discover stage for finding relevant sources - Optimized for Performance."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Discover stage.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = config or {}
        self.llm_config = self.config.get("llm", {})
        self.stage_config = self.config.get("pipeline", {}).get("discover", {})
        
        # Create LLM client for relevance scoring
        self.llm = create_llm_client(self.llm_config)
        
        # Create search client using API and stage config
        apis_config = self.config.get("apis", {})
        search_apis = apis_config.get("search", {})
        search_config = {
            **search_apis,
            "discover": self.stage_config
        }
        self.search_client = SearchClient(search_config)
        
        # Get model configuration
        model_config = self.llm_config.get("models", {}).get("discover", {})
        self.model_name = model_config.get("name", self.llm_config.get("default_model"))
        self.temperature = model_config.get("temperature", 0.3)
        self.max_tokens = model_config.get("max_tokens", 1000)
        
        # Get stage configuration - optimized defaults
        self.min_sources_per_question = self.stage_config.get("min_sources_per_question", 2)  # Reduced from 3
        self.min_relevance_score = self.stage_config.get("min_relevance_score", 0.6)  # Lowered threshold
        self.required_source_types = self.stage_config.get(
            "required_source_types",
            ["academic", "journal", "reference", "article", "blog"]
        )
        
        # Performance optimizations
        self.max_sources_to_process = self.stage_config.get("max_sources_to_process", 10)  # Limit processing
        self.batch_size = self.stage_config.get("batch_size", 5)  # Batch LLM calls
        self.enable_parallel_processing = self.stage_config.get("enable_parallel_processing", True)
        
        # Caches
        self._metadata_cache = {}
        self._relevance_cache = {}

        # Default cross-relevance method
        self.cross_relevance_func = fast_keyword_cross_relevance
        
        # Allow override from config
        relevance_method = self.stage_config.get("cross_relevance_method", "keyword")
        if relevance_method == "llm":
            self.cross_relevance_func = lambda sources, query: llm_cross_relevance(sources, query, self.llm)
        elif relevance_method == "semantic":
            embedding_func = self.stage_config.get("embedding_function")  # User provides this
            self.cross_relevance_func = lambda sources, query: semantic_cross_relevance(sources, query, embedding_func)

    def process(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Process a structured query to find sources - Optimized version.
        
        Args:
            query: Structured query from Define stage
            
        Returns:
            Dictionary of discovered sources
        """
        start_time = time.time()
        print(f"Starting optimized discover process...")
        
        # Limit the number of sub-questions processed for performance
        max_questions = min(len(query["sub_questions"]), 3)  # Process max 3 questions
        sub_questions = query["sub_questions"][:max_questions]
        
        if self.enable_parallel_processing:
            all_sources = self._process_parallel(query, sub_questions)
        else:
            all_sources = self._process_sequential(query, sub_questions)
        
        print(f"Found {len(all_sources)} sources before deduplication")
        
        # Fast deduplication
        unique_sources = self._fast_deduplicate_sources(all_sources)
        print(f"After deduplication: {len(unique_sources)} sources")
        
        # Limit sources processed for relevance scoring
        if len(unique_sources) > self.max_sources_to_process:
            # Keep top sources based on simple heuristics first
            unique_sources = self._pre_filter_sources(unique_sources)[:self.max_sources_to_process]
        
        # Batch relevance scoring
        if unique_sources:
            self._batch_calculate_relevance(unique_sources, query)
        
        # Perform cross-question relevance (keyword-based only)
        self.cross_relevance_func(unique_sources, query)
        
        # Simple ranking
        ranked_sources = self._fast_rank_sources(unique_sources)
        
        # Quick coverage analysis
        coverage = self._fast_analyze_coverage(ranked_sources, query, max_questions)
        
        # Skip gap filling for performance
        coverage["gaps"] = []
        
        end_time = time.time()
        print(f"Discover process completed in {end_time - start_time:.2f} seconds")
        
        return {
            "sources": ranked_sources[:15],  # Limit final results
            "coverage": coverage
        }
    
    def _process_parallel(self, query: Dict[str, Any], sub_questions: List[str]) -> List[Dict[str, Any]]:
        """Process sub-questions in parallel using ThreadPoolExecutor."""
        all_sources = []
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit search tasks
            future_to_idx = {}
            for idx, sub_question in enumerate(sub_questions):
                future = executor.submit(self._process_single_question, query, sub_question, idx)
                future_to_idx[future] = idx
            
            # Collect results
            for future in as_completed(future_to_idx):
                try:
                    sources = future.result(timeout=30)  # 30 second timeout per question
                    all_sources.extend(sources)
                except Exception as e:
                    idx = future_to_idx[future]
                    print(f"Error processing question {idx}: {str(e)}")
        
        return all_sources
    
    def _process_sequential(self, query: Dict[str, Any], sub_questions: List[str]) -> List[Dict[str, Any]]:
        """Process sub-questions sequentially."""
        all_sources = []
        
        for idx, sub_question in enumerate(sub_questions):
            try:
                sources = self._process_single_question(query, sub_question, idx)
                all_sources.extend(sources)
            except Exception as e:
                print(f"Error processing question {idx}: {str(e)}")
        
        return all_sources
    
    def _process_single_question(self, query: Dict[str, Any], sub_question: str, idx: int) -> List[Dict[str, Any]]:
        """Process a single sub-question."""
        sources = []
        
        # Simpler search query
        search_query = f"{query['research_question']} {sub_question}"
        print(f"Processing question {idx+1}: {sub_question[:100]}...")
        
        # Get fewer results per question for speed
        try:
            results = self.search_client.search(search_query, num_results=3)  # Reduced from 10
        except Exception as e:
            print(f"Error searching for question {idx}: {str(e)}")
            return []
        
        print(f"Got {len(results)} search results")
        
        for result in results:
            try:
                if not result.get("url"):
                    continue
                
                # Fast metadata extraction (cache + minimal scraping)
                metadata = self._fast_fetch_metadata(result["url"])
                
                source = {
                    "url": result["url"],
                    "title": result.get("title", "Untitled")[:200],  # Truncate long titles
                    "type": self._fast_determine_source_type(result["url"]),
                    "relevance": 0.7,  # Default - will be updated in batch
                    "sub_questions": [idx],
                    "metadata": metadata,
                    "content": result.get("snippet", "")[:500],  # Limit content length
                    "search_provider": result.get("source", "unknown")
                }
                
                if self._fast_validate_source(source):
                    sources.append(source)
                    
            except Exception as e:
                print(f"Error processing result: {str(e)}")
                continue
        
        return sources
    
    def _fast_fetch_metadata(self, url: str) -> Dict[str, Any]:
        """Fast metadata fetching with aggressive caching and limits."""
        # Check cache first
        if url in self._metadata_cache:
            return self._metadata_cache[url]
        
        try:
            # Very aggressive limits
            response = requests.get(
                url,
                timeout=2,  # Very short timeout
                headers={'User-Agent': 'Mozilla/5.0'},
                stream=True
            )
            response.raise_for_status()
            
            # Read only first 10KB
            content = next(response.iter_content(10 * 1024))
            
            # Parse only title and essential meta tags
            soup = BeautifulSoup(
                content, 
                'html.parser', 
                parse_only=SoupStrainer(['title', 'meta'])
            )
            
            metadata = {
                "title": soup.title.string[:100] if soup.title else None,
                "description": None
            }
            
            # Get only description meta tag
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            if desc_tag:
                metadata['description'] = desc_tag.get('content', '')[:200]
            
            # Cache result
            self._metadata_cache[url] = metadata
            return metadata
            
        except Exception as e:
            # Return minimal metadata and cache the failure
            metadata = {"error": str(e)[:50]}
            self._metadata_cache[url] = metadata
            return metadata
    
    def _fast_determine_source_type(self, url: str) -> str:
        """Fast source type determination using URL patterns."""
        domain = urlparse(url).netloc.lower()
        
        # Use simple string matching for speed
        if '.edu' in domain or '.ac.' in domain:
            return "academic"
        elif any(d in domain for d in ["arxiv", "scholar", "researchgate"]):
            return "journal"
        elif any(d in domain for d in ["wikipedia", "britannica"]):
            return "reference"
        elif any(d in domain for d in ["medium", "dev.to", "github"]):
            return "blog"
        else:
            return "article"
    
    def _fast_validate_source(self, source: Dict[str, Any]) -> bool:
        """Fast source validation with minimal checks."""
        # Only check essential fields
        if not source.get("url") or not source.get("title"):
            return False
        
        # Quick URL validation
        try:
            result = urlparse(source["url"])
            return bool(result.scheme and result.netloc)
        except:
            return False
    
    def _fast_deduplicate_sources(self, sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Fast deduplication using sets and simple title comparison."""
        seen_urls = set()
        seen_titles = set()
        unique_sources = []
        
        for source in sources:
            url = source["url"]
            title = source["title"].lower()[:50]  # Use only first 50 chars for comparison
            
            if url in seen_urls or title in seen_titles:
                continue
                
            seen_urls.add(url)
            seen_titles.add(title)
            unique_sources.append(source)
        
        return unique_sources
    
    def _pre_filter_sources(self, sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Pre-filter sources using simple heuristics before expensive operations."""
        def score_heuristic(source):
            score = 0
            
            # Domain quality
            domain = urlparse(source["url"]).netloc.lower()
            if any(d in domain for d in [".edu", ".gov", ".org"]):
                score += 3
            elif any(d in domain for d in ["arxiv", "scholar", "research"]):
                score += 2
            
            # Title quality (longer titles often better)
            if len(source["title"]) > 50:
                score += 1
                
            # Content availability
            if source.get("content") and len(source["content"]) > 100:
                score += 1
                
            return score
        
        return sorted(sources, key=score_heuristic, reverse=True)
    
    def _batch_calculate_relevance(self, sources: List[Dict[str, Any]], query: Dict[str, Any]) -> None:
        """Calculate relevance scores in batches for efficiency."""
        # Process sources in batches
        for i in range(0, len(sources), self.batch_size):
            batch = sources[i:i + self.batch_size]
            
            # Create batch prompt
            sources_text = "\n\n".join([
                f"Source {j+1}:\nTitle: {source['title']}\nSnippet: {source.get('content', '')[:200]}"
                for j, source in enumerate(batch)
            ])
            
            prompt = f"""Rate relevance (0.0-1.0) for research: "{query['research_question']}"

{sources_text}

Respond with only comma-separated scores: 0.7,0.8,0.6"""

            try:
                response = self.llm.complete(
                    [{"role": "user", "content": prompt}],
                    model=self.model_name,
                    temperature=0.1,
                    max_tokens=50
                )
                
                if isinstance(response, dict) and "choices" in response:
                    scores_text = response["choices"][0]["message"]["content"].strip()
                    scores = [float(s.strip()) for s in scores_text.split(",")]
                    scores = [max(0.0, min(1.0, s)) for s in scores]
                    
                    # Update source relevance scores
                    for j, score in enumerate(scores):
                        if j < len(batch):
                            batch[j]["relevance"] = score
                            
            except Exception as e:
                print(f"Batch relevance scoring failed: {str(e)}")
                # Keep default scores

    
    def _fast_rank_sources(self, sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Fast ranking using simple scoring."""
        def quick_score(source):
            score = source["relevance"]
            
            # Boost for multiple questions
            score *= (1 + 0.1 * len(source["sub_questions"]))
            
            # Domain boost
            domain = urlparse(source["url"]).netloc.lower()
            if any(d in domain for d in [".edu", ".gov", "arxiv"]):
                score *= 1.2
            
            return score
        
        return sorted(sources, key=quick_score, reverse=True)
    
    def _fast_analyze_coverage(self, sources: List[Dict[str, Any]], query: Dict[str, Any], num_questions: int) -> Dict[str, Any]:
        """Fast coverage analysis."""
        coverage = {i: 0 for i in range(num_questions)}
        
        for source in sources:
            for q_idx in source["sub_questions"]:
                if q_idx < num_questions:
                    coverage[q_idx] += 1
        
        return {
            "total_sources": len(sources),
            "coverage_by_question": coverage,
            "gaps": []  # Skip gap analysis for performance
        }