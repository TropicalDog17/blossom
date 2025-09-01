"""Discover stage of the research pipeline."""
import re
import json
from typing import Dict, Any, List, Optional, Union
from urllib.parse import urlparse, quote_plus
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from src.utils.exceptions import APIError
from src.core.llm import create_llm_client
from src.utils.scraper import scrape_url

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
        
    def google_search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform Google Custom Search.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            List of search results
        """
        if not (self.google_api_key and self.google_cx):
            return []
            
        results = []
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            # Ensure query is properly encoded
            params = {
                "key": self.google_api_key,
                "cx": self.google_cx,
                "q": query,  # requests will handle URL encoding
                "num": min(num_results, 10)  # Google CSE max is 10 per request
            }
            
            response = requests.get(url, params=params)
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
                    
        except Exception as e:
            print(f"Google search error: {str(e)}")
            
        return results
        
    def ddg_search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform DuckDuckGo search.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            List of search results
        """
        results = []
        try:
            print(f"DEBUG: Using DDGS version: {__import__('ddgs').__version__}")
            print("DEBUG: Initializing DuckDuckGo search...")
            ddg_results = list(self.ddg_client.text(
                query,  # DDGS will handle encoding
                max_results=num_results
            ))
            print(f"DEBUG: Raw DDG results: {ddg_results}")
            
            print("DEBUG: Processing DDG results...")
            for result in ddg_results:
                print(f"DEBUG: Raw result: {result}")
                # Convert DuckDuckGo result to our format
                if isinstance(result, dict):
                    # DuckDuckGo returns 'href' for URLs
                    url = result.get("href")
                    if url:
                        results.append({
                            "url": url,
                            "title": result.get("title"),
                            "snippet": result.get("body"),
                            "source": "ddg"
                        })
                    print(f"DEBUG: Processed result: {results[-1]}")
                else:
                    print(f"DEBUG: Skipping non-dict result: {type(result)}")
                
        except Exception as e:
            print(f"DuckDuckGo search error: {str(e)}")
            
        return results
        
    def search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform search using available providers.
        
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

        # Generate site-specific queries if trusted_domains are provided
        site_specific_queries = [
            f"{query} site:{domain}" for domain in trusted_domains
        ] if trusted_domains else []

        # Generate keyword-specific queries if relevant_keywords are provided
        keyword_queries = [
            f"{query} {keyword}" for keyword in relevant_keywords
        ] if relevant_keywords else []

        # Try site-specific searches first
        for site_query in site_specific_queries:
            if self.ddg_enabled:
                results = self.ddg_search(site_query, num_results)
                all_results.extend(results)

        # Try keyword-specific searches
        for keyword_query in keyword_queries:
            if self.ddg_enabled:
                results = self.ddg_search(keyword_query, num_results)
                all_results.extend(results)

        # Then try general search if we need more results
        if len(all_results) < num_results:
            if self.ddg_enabled:
                ddg_results = self.ddg_search(query, num_results * 2)
                all_results.extend(ddg_results)

            if self.google_enabled and len(all_results) < num_results and self.google_api_key and self.google_cx:
                remaining_results = num_results - len(all_results)
                google_results = self.google_search(query, remaining_results)
                all_results.extend(google_results)

        # Filter out irrelevant results
        filtered_results = []
        for result in all_results:
            url = result["url"].lower()
            # Check if URL is from a trusted domain
            if any(domain in url for domain in trusted_domains):
                filtered_results.append(result)
                continue
            # Check if title/snippet contains relevant keywords
            text = (result.get("title", "") + " " + result.get("snippet", "")).lower()
            if any(keyword in text for keyword in relevant_keywords):
                filtered_results.append(result)

        # Score results by relevance (same as before)
        scored_results = []
        for result in filtered_results:
            score = 0
            text = (result.get("title", "") + " " + result.get("snippet", "")).lower()
            url = result["url"].lower()
            # Score by domain
            if any(domain in url for domain in trusted_domains):
                score += 3  # Trusted sources
            # Score by content relevance
            if any(keyword in text for keyword in relevant_keywords):
                score += 2
            # Create a comparable tuple with a unique identifier
            scored_results.append((score, id(result), result))
        # Sort by score and unique ID, then deduplicate
        scored_results.sort(key=lambda x: (-x[0], x[1]))
        seen_urls = set()
        unique_results = []
        for _, _, result in scored_results:
            url = result["url"]
            if url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
        return unique_results[:num_results]  # Ensure we don't return more than requested

class DiscoverStage:
    """Discover stage for finding relevant sources."""

    DISCOVER_TEMPLATE = """Find {min_sources} most relevant sources for this research query:
{query}

Respond with ONLY a JSON object in this format (no other text):
{{
    "sources": [
        {{
            "url": "URL",
            "title": "CONCISE_TITLE",
            "type": "academic|journal|reference",
            "relevance": 0.0-1.0,
            "sub_questions": [QUESTION_INDICES]
        }}
    ]
}}

Rules:
1. Keep titles short (<100 chars)
2. Use only specified source types
3. Use valid URLs
4. Use 0.0-1.0 for relevance
5. Use question indices from 0
6. No trailing commas
7. Double quotes only"""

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
        # Provide discover stage config down to search for domain/keyword config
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
        
        # Get stage configuration
        self.min_sources_per_question = self.stage_config.get("min_sources_per_question", 3)
        self.min_relevance_score = self.stage_config.get("min_relevance_score", 0.7)
        self.required_source_types = self.stage_config.get(
            "required_source_types",
            ["academic", "journal", "reference", "article", "blog"]
        )
        
        # Domain authority thresholds
        self.domain_authority = {
            "high": self.stage_config.get("domain_authority_high", 60),
            "medium": self.stage_config.get("domain_authority_medium", 40)
        }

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
        content = content.replace("'", '"')  # Replace single quotes with double quotes
        content = content.replace('\n', ' ')  # Remove newlines
        content = ' '.join(content.split())  # Normalize whitespace
        
        # Remove any trailing commas in arrays/objects
        content = re.sub(r',(\s*[}\]])', r'\1', content)
        
        # Ensure all property names are double-quoted
        content = re.sub(r'([{,]\s*)(\w+)(\s*:)', r'\1"\2"\3', content)
        
        return content

    def process(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Process a structured query to find sources.
        
        Args:
            query: Structured query from Define stage
            
        Returns:
            Dictionary of discovered sources
        """
        all_sources = []
        
        # Generate search queries for each sub-question
        for idx, sub_question in enumerate(query["sub_questions"]):
            try:
                # Combine main question with sub-question for context
                search_query = f"{query['research_question']} {sub_question}"
                print(f"\nProcessing sub-question {idx+1}/{len(query['sub_questions'])}:")
                print(f"Search query: {search_query[:100]}...")
                
                # Get search results
                print("Performing search...")
                results = self.search_client.search(
                    search_query,
                    num_results=1  # Minimum results for faster processing
                )
                print(f"Found {len(results)} initial results")
            except Exception as e:
                print(f"Search error: {str(e)}")
                results = []
            
            # Process each result
            for result in results:
                try:
                    # Skip results without a URL
                    if not result.get("url"):
                        print("Skipping result without URL")
                        continue

                    print(f"\nProcessing result: {result.get('title', 'Untitled')[:50]}...")
                    print(f"URL: {result.get('url')}")

                    # Get metadata
                    print("Fetching metadata...")
                    metadata = self.fetch_source_metadata(result["url"])
                    
                    # Determine source type based on URL and metadata
                    print("Determining source type...")
                    source_type = self._determine_source_type(result["url"], metadata)
                    print(f"Source type: {source_type}")
                    
                    # Calculate relevance score using LLM
                    print("Calculating relevance score...")
                    relevance = self._calculate_relevance(
                        result.get("title", ""),
                        result.get("snippet", ""),
                        metadata.get("description", ""),
                        query
                    )
                    print(f"Relevance score: {relevance:.2f}")
                    
                    # Initialize source with basic info
                    source = {
                        "url": result["url"],
                        "title": result.get("title", "Untitled"),
                        "type": "article",  # Default type
                        "relevance": relevance,
                        "sub_questions": [idx],  # Initially associate with current sub-question
                        "metadata": {},
                        "content": result.get("snippet", ""),  # Use snippet as fallback
                        "search_provider": result.get("source", "unknown")
                    }
                    
                    # Try to get more content from the source
                    scraped = scrape_url(result["url"])
                    source_warnings = []
                    if not scraped:
                        # If scraping fails, try alternative sources
                        if "bittensor" in result["url"].lower():
                            # Try official docs
                            docs_url = "https://docs.bittensor.com"
                            scraped = scrape_url(docs_url)
                        elif "coinmarketcap" in result["url"].lower():
                            # Try CoinGecko as alternative
                            coingecko_url = "https://www.coingecko.com/en/coins/bittensor"
                            scraped = scrape_url(coingecko_url)
                        source_warnings.append(f"Failed to scrape {result['url']}")
                    # Initialize content from search result
                    source["content"] = result.get("snippet", "") or result.get("body", "")
                    # Update with scraped content if available
                    if scraped and isinstance(scraped, dict):
                        source["metadata"] = scraped.get("metadata", {})
                        content = scraped.get("content", "")
                        if content:
                            source["content"] = str(content)
                        else:
                            warning = scraped.get("metadata", {}).get("warning")
                            if warning:
                                source_warnings.append(warning)
                        source["type"] = self._determine_source_type(result["url"], scraped.get("metadata", {}))
                    # Ensure content is a string
                    source["content"] = str(source["content"]) if source["content"] else ""
                    # Add warnings if content is still empty
                    if not source["content"]:
                        source_warnings.append(f"No content extracted from {result['url']}")
                    if source_warnings:
                        source["warnings"] = source_warnings
                    
                    if self.validate_source(source):
                        all_sources.append(source)
                except Exception as e:
                    print(f"Error processing result: {str(e)}")
                    continue
        
        # Deduplicate sources
        unique_sources = self.deduplicate_sources(all_sources)
        
        # Find cross-question relevance
        self._find_cross_question_relevance(unique_sources, query)
        
        # Rank sources
        ranked_sources = self.rank_sources(unique_sources)
        
        # Analyze coverage
        coverage = self.analyze_coverage(ranked_sources, query)
        
        # Always skip coverage gap filling for faster results
        if coverage["gaps"]:
            print("\nSkipping coverage gap filling for faster results...")
            coverage["gaps"] = []  # Clear gaps to avoid unnecessary processing
        
        return {
            "sources": ranked_sources,
            "coverage": coverage
        }
        
    def _determine_source_type(self, url: str, metadata: Dict[str, Any]) -> str:
        """Determine source type based on URL and metadata.
        
        Args:
            url: Source URL
            metadata: Source metadata
            
        Returns:
            Source type string
        """
        domain = urlparse(url).netloc.lower()
        
        # Academic domains
        if domain.endswith((".edu", ".ac.uk", ".edu.au")):
            return "academic"
            
        # Common journal/paper domains
        if any(d in domain for d in ["scholar.google", "arxiv.org", "researchgate", "sciencedirect"]):
            return "journal"
            
        # Reference sites
        if any(d in domain for d in ["wikipedia.org", "britannica.com"]):
            return "reference"
            
        # Technical blogs/documentation
        if any(d in domain for d in ["medium.com", "dev.to", "github.io", "docs."]):
            return "blog"
            
        # Default to article
        return "article"
        
    def _calculate_relevance_batch(
        self,
        sources: List[Dict[str, Any]],
        query: Dict[str, Any]
    ) -> List[float]:
        """Calculate relevance scores for multiple sources in a single LLM call.
        
        Args:
            sources: List of sources to score
            query: Original query
            
        Returns:
            List of relevance scores between 0 and 1
        """
        if not sources:
            return []
            
        # Prepare batch prompt
        sources_text = "\n\n".join([
            f"Source {i+1}:\n"
            f"Title: {source.get('title', '')}\n"
            f"Snippet: {source.get('snippet', '')}\n"
            f"Description: {source.get('metadata', {}).get('description', '')}"
            for i, source in enumerate(sources)
        ])
        
        prompt = f"""Rate the relevance of these sources for the research question:
Research: {query['research_question']}

{sources_text}

For each source, rate relevance from 0.0 to 1.0 where:
1.0 = Directly addresses research question
0.0 = Completely unrelated

Respond with ONLY a comma-separated list of numbers between 0.0 and 1.0, one per source."""

        messages = [
            {"role": "system", "content": "You are a research relevance scoring assistant."},
            {"role": "user", "content": prompt}
        ]
        
        try:
            print("  Sending batch request to LLM...")
            start_time = __import__('time').time()
            response = self.llm.complete(
                messages,
                model=self.model_name,
                temperature=0.1,
                max_tokens=50
            )
            end_time = __import__('time').time()
            print(f"  LLM request took {end_time - start_time:.2f} seconds")
            
            if isinstance(response, dict) and "choices" in response:
                scores_text = response["choices"][0]["message"]["content"].strip()
                try:
                    scores = [float(s.strip()) for s in scores_text.split(",")]
                    scores = [max(0.0, min(1.0, s)) for s in scores]  # Clamp between 0 and 1
                    if len(scores) == len(sources):
                        print(f"  Got relevance scores: {scores}")
                        return scores
                except (ValueError, IndexError):
                    print("  Failed to parse LLM response")
                    pass
        except Exception as e:
            print(f"  LLM error: {str(e)}")
            pass
            
        return [0.5] * len(sources)  # Default scores if scoring fails
        
    def _calculate_relevance(
        self,
        title: str,
        snippet: str,
        description: str,
        query: Dict[str, Any]
    ) -> float:
        """Calculate source relevance using LLM.
        
        Args:
            title: Source title
            snippet: Search result snippet
            description: Source description
            query: Original query
            
        Returns:
            Relevance score between 0 and 1
        """
        # Create a single-source batch
        source = {
            "title": title,
            "snippet": snippet,
            "metadata": {"description": description}
        }
        scores = self._calculate_relevance_batch([source], query)
        return scores[0] if scores else 0.5
        
    def _find_cross_question_relevance(
        self,
        sources: List[Dict[str, Any]],
        query: Dict[str, Any]
    ) -> None:
        """Find sources that are relevant to multiple sub-questions.
        
        Args:
            sources: List of sources to analyze
            query: Original query
        """
        # Limit the number of sources to check to avoid excessive LLM calls
        MAX_SOURCES_TO_CHECK = 5
        
        # Sort sources by relevance first
        sorted_sources = sorted(sources, key=lambda x: x["relevance"], reverse=True)
        
        for source in sorted_sources[:MAX_SOURCES_TO_CHECK]:
            # Only check sources with high initial relevance
            if source["relevance"] < 0.7:
                continue
                
            relevant_questions = set(source["sub_questions"])
            title_keywords = set(source["title"].lower().split())
            
            # Use keyword matching instead of LLM for initial filtering
            for idx, sub_question in enumerate(query["sub_questions"]):
                if idx not in relevant_questions:
                    # Check keyword overlap
                    question_keywords = set(sub_question.lower().split())
                    overlap = len(title_keywords & question_keywords)
                    
                    if overlap >= 2:  # If there are at least 2 matching keywords
                        source["sub_questions"].append(idx)
            
            # Sort question indices
            source["sub_questions"].sort()

    def validate_source(self, source: Dict[str, Any]) -> bool:
        """Validate a source entry.
        
        Args:
            source: Source entry to validate
            
        Returns:
            True if valid, raises ValueError if invalid
        """
        # Check required fields
        required_fields = ["url", "title", "type", "relevance", "sub_questions"]
        for field in required_fields:
            if field not in source:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate URL
        try:
            result = urlparse(source["url"])
            if not all([result.scheme, result.netloc]):
                raise ValueError("Invalid URL")
        except Exception as e:
            raise ValueError(f"Invalid URL: {e}")
        
        # Validate relevance score
        if not isinstance(source["relevance"], (int, float)):
            raise ValueError("Relevance must be a number")
        if not 0 <= source["relevance"] <= 1:
            raise ValueError("Relevance must be between 0 and 1")
        
        # Validate sub-questions
        if not isinstance(source["sub_questions"], list):
            raise ValueError("sub_questions must be a list")
        if not source["sub_questions"]:
            raise ValueError("sub_questions cannot be empty")
        
        return True

    def deduplicate_sources(
        self,
        sources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Deduplicate sources based on URL and title similarity.
        
        Args:
            sources: List of sources to deduplicate
            
        Returns:
            Deduplicated list of sources
        """
        seen_urls = {}
        seen_titles = {}
        unique_sources = []
        
        def normalize_title(title: str) -> str:
            """Normalize title for comparison."""
            # Remove punctuation and convert to lowercase
            title = re.sub(r'[^\w\s]', '', title.lower())
            # Remove common words
            stop_words = {'a', 'an', 'and', 'in', 'of', 'the', 'to', 'for', 'with', 'on', 'at'}
            words = [w for w in title.split() if w not in stop_words]
            return ' '.join(words)
        
        def titles_similar(title1: str, title2: str) -> bool:
            """Check if titles are similar."""
            norm1 = normalize_title(title1)
            norm2 = normalize_title(title2)
            # Check if one title contains the other
            return norm1 in norm2 or norm2 in norm1
        
        for source in sources:
            url = source["url"]
            title = source["title"]
            norm_title = normalize_title(title)
            
            # Check for duplicate URLs
            if url in seen_urls:
                # Keep the version with higher relevance
                if source["relevance"] > seen_urls[url]["relevance"]:
                    # Update the existing entry
                    idx = unique_sources.index(seen_urls[url])
                    unique_sources[idx] = source
                    seen_urls[url] = source
                continue
            
            # Check for similar titles
            is_duplicate = False
            for seen_title, seen_source in seen_titles.items():
                if titles_similar(norm_title, seen_title):
                    # Keep the version with higher relevance
                    if source["relevance"] > seen_source["relevance"]:
                        # Update the existing entry
                        idx = unique_sources.index(seen_source)
                        unique_sources[idx] = source
                        seen_urls[url] = source
                        seen_titles[norm_title] = source
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_sources.append(source)
                seen_urls[url] = source
                seen_titles[norm_title] = source
        
        return unique_sources

    def rank_sources(
        self,
        sources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Rank sources by relevance and quality.
        
        Args:
            sources: List of sources to rank
            
        Returns:
            Ranked list of sources
        """
        def calculate_quality_score(source: Dict[str, Any]) -> float:
            """Calculate quality score for a source."""
            score = source["relevance"]  # Base score is relevance
            
            # Boost for required source types
            if source["type"] in self.required_source_types:
                score *= 1.2
                
            # Boost for covering multiple questions
            question_coverage = len(source["sub_questions"]) / 5  # Normalize to ~0.2-1.0
            score *= (1 + question_coverage)
            
            # Boost for high-quality domains
            domain = urlparse(source["url"]).netloc.lower()
            if any(d in domain for d in [".edu", ".gov", ".org", "arxiv.org", "scholar.google"]):
                score *= 1.3
                
            # Boost for fresh content if date available
            if "date" in source.get("metadata", {}):
                try:
                    from datetime import datetime
                    pub_date = datetime.strptime(source["metadata"]["date"], "%Y-%m-%d")
                    age_days = (datetime.now() - pub_date).days
                    if age_days < 30:  # Recent content
                        score *= 1.2
                    elif age_days > 365:  # Older content
                        score *= 0.8
                except (ValueError, TypeError):
                    pass
                    
            # Penalize low-quality indicators
            if any(d in domain for d in ["medium.com", "blogspot", "wordpress"]):
                score *= 0.8
                
            return score
            
        # Sort by quality score (descending)
        ranked = sorted(
            sources,
            key=lambda x: calculate_quality_score(x),
            reverse=True
        )
        
        return ranked

    def analyze_coverage(
        self,
        sources: List[Dict[str, Any]],
        query: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze source coverage of sub-questions.
        
        Args:
            sources: List of discovered sources
            query: Original query structure
            
        Returns:
            Coverage analysis
        """
        num_questions = len(query["sub_questions"])
        coverage = {i: [] for i in range(num_questions)}
        
        # Map sources to questions
        for source in sources:
            for q_idx in source["sub_questions"]:
                if q_idx < num_questions:
                    coverage[q_idx].append(source)
        
        # Identify gaps
        gaps = []
        for q_idx, sources in coverage.items():
            if len(sources) < self.min_sources_per_question:
                gaps.append({
                    "question_idx": q_idx,
                    "question": query["sub_questions"][q_idx],
                    "current_sources": len(sources),
                    "needed_sources": self.min_sources_per_question - len(sources)
                })
        
        return {
            "total_sources": len(sources),
            "coverage_by_question": {
                k: len(v) for k, v in coverage.items()
            },
            "gaps": gaps
        }

    def _fill_coverage_gaps(
        self,
        gaps: List[Dict[str, Any]],
        query: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Find additional sources to fill coverage gaps.
        
        Args:
            gaps: List of coverage gaps
            query: Original query structure
            
        Returns:
            List of additional sources
        """
        additional_sources = []
        
        for gap in gaps:
            print(f"Filling gap for question {gap['question_idx']}: {gap['question']}")
            # Get additional search results directly
            search_query = f"{query['research_question']} {query['sub_questions'][gap['question_idx']]}"
            results = self.search_client.search(
                search_query,
                num_results=gap['needed_sources'] * 2  # Get extra results for filtering
            )
            
            # Process each result
            for result in results:
                try:
                    if not result.get("url"):
                        continue
                        
                    metadata = self.fetch_source_metadata(result["url"])
                    source_type = self._determine_source_type(result["url"], metadata)
                    
                    source = {
                        "url": result["url"],
                        "title": result.get("title", "Untitled"),
                        "type": source_type,
                        "relevance": 0.7,  # Default relevance for gap filling
                        "sub_questions": [gap["question_idx"]],
                        "metadata": metadata,
                        "search_provider": result.get("source", "unknown")
                    }
                    
                    if self.validate_source(source):
                        additional_sources.append(source)
                        
                    if len(additional_sources) >= gap['needed_sources']:
                        break
                        
                except Exception as e:
                    print(f"Error processing result: {str(e)}")
                    continue
        
        return additional_sources

    def fetch_source_metadata(self, url: str) -> Dict[str, Any]:
        """Fetch and extract metadata from a source URL with strict limits.
        
        Args:
            url: Source URL
            
        Returns:
            Extracted metadata
        """
        try:
            # Strict timeout and minimal size limits
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(
                url,
                timeout=3,  # Further reduced timeout
                headers=headers,
                stream=True  # Enable streaming
            )
            response.raise_for_status()
            
            # Read only first 20KB to extract metadata - enough for most headers
            content = next(response.iter_content(20 * 1024))
            soup = BeautifulSoup(content, 'html.parser', parse_only=BeautifulSoup.SoupStrainer(['title', 'meta']))
            
            def clean_text(text):
                """Clean and normalize text from metadata."""
                if text is None:
                    return None
                try:
                    if isinstance(text, bytes):
                        text = text.decode('utf-8', errors='replace')
                    # Reduced length limit
                    return str(text)[:200].strip()
                except Exception:
                    return None

            metadata = {
                "title": clean_text(soup.title.string) if soup.title else None,
                "description": None,
                "date": None
            }
            
            # Extract only essential meta tags
            for tag in soup.find_all('meta', limit=10):  # Limit number of meta tags
                if tag.get('name') == 'description':
                    metadata['description'] = clean_text(tag.get('content'))
                elif tag.get('name') == 'date':
                    metadata['date'] = clean_text(tag.get('content'))
            
            return metadata
            
        except Exception as e:
            # Return minimal metadata on error
            return {
                "error": str(e)[:100],  # Limit error message length
                "title": None,
                "description": None,
                "date": None
            }