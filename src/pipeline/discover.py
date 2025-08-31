"""Source discovery stage of the research pipeline."""

import asyncio
from typing import Dict, List, Type

from ..core.models import ResearchQuery, SourceType
from ..integrations.base import BaseSourceIntegration, SourceResult
from ..integrations.technical import GitHubIntegration, ReadTheDocsIntegration
from ..integrations.crypto import EtherscanIntegration, CoinGeckoIntegration
from ..integrations.market import AlphaVantageIntegration, DefiLlamaIntegration


class SourceDiscoverer:
    """Handles discovery of relevant sources for research queries."""
    
    # Map domains to relevant source integrations
    DOMAIN_SOURCES = {
        "technical": [
            GitHubIntegration,
            ReadTheDocsIntegration
        ],
        "cryptocurrency": [
            EtherscanIntegration,
            CoinGeckoIntegration,
            DefiLlamaIntegration
        ],
        "economic": [
            AlphaVantageIntegration,
            DefiLlamaIntegration,
            CoinGeckoIntegration
        ]
    }
    
    def __init__(
        self,
        config: Dict,
        min_sources: int = 3,
        timeout: int = 30
    ):
        """Initialize the source discoverer.
        
        Args:
            config: Configuration dictionary with API settings
            min_sources: Minimum number of sources per sub-question
            timeout: Maximum time to wait for sources (seconds)
        """
        self.config = config
        self.min_sources = min_sources
        self.timeout = timeout
        
        # Initialize integrations
        self.integrations: Dict[str, List[BaseSourceIntegration]] = {}
        for domain, integration_classes in self.DOMAIN_SOURCES.items():
            self.integrations[domain] = []
            for cls in integration_classes:
                name = cls.__name__.lower().replace("integration", "")
                if name in config["sources"]:
                    settings = config["sources"][name]
                    integration = cls(
                        base_url=settings["base_url"],
                        rate_limit=settings["rate_limit"],
                        api_key=settings.get("api_key")
                    )
                    self.integrations[domain].append(integration)
    
    async def _search_integration(
        self,
        integration: BaseSourceIntegration,
        query: str
    ) -> List[SourceResult]:
        """Search a single integration asynchronously.
        
        Args:
            integration: Source integration to search
            query: Search query
            
        Returns:
            List of results
        """
        try:
            return integration.search(query)
        except Exception as e:
            print(f"Error searching {integration.__class__.__name__}: {e}")
            return []
    
    async def _search_domain(
        self,
        domain: str,
        query: str
    ) -> List[SourceResult]:
        """Search all integrations for a domain.
        
        Args:
            domain: Domain to search
            query: Search query
            
        Returns:
            Combined results from all integrations
        """
        tasks = [
            self._search_integration(integration, query)
            for integration in self.integrations[domain]
        ]
        
        results = await asyncio.gather(*tasks)
        return [r for sublist in results for r in sublist]
    
    def discover_sources(
        self,
        query: ResearchQuery
    ) -> Dict[str, List[SourceResult]]:
        """Discover sources for a research query.
        
        Args:
            query: Research query to find sources for
            
        Returns:
            Dictionary mapping sub-questions to source results
        """
        sources = {}
        
        # Create event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            for sub_q in query.sub_questions:
                # Search relevant domains
                tasks = [
                    self._search_domain(query.domain.value, sub_q)
                ]
                
                # Add secondary domains if relevant
                if query.domain.value == "cryptocurrency":
                    tasks.append(self._search_domain("technical", sub_q))
                    tasks.append(self._search_domain("economic", sub_q))
                
                # Run searches with timeout
                results = loop.run_until_complete(
                    asyncio.wait_for(
                        asyncio.gather(*tasks),
                        timeout=self.timeout
                    )
                )
                
                # Combine and deduplicate results
                all_results = []
                seen_urls = set()
                for domain_results in results:
                    for result in domain_results:
                        if result.url not in seen_urls:
                            all_results.append(result)
                            seen_urls.add(result.url)
                
                sources[sub_q] = all_results[:10]  # Limit to top 10 sources
                
                # Check minimum sources
                if len(sources[sub_q]) < self.min_sources:
                    print(f"Warning: Only found {len(sources[sub_q])} sources for: {sub_q}")
        
        finally:
            loop.close()
        
        return sources
    
    def validate_sources(
        self,
        sources: Dict[str, List[SourceResult]]
    ) -> Dict[str, List[SourceResult]]:
        """Validate discovered sources.
        
        Args:
            sources: Dictionary of sources per sub-question
            
        Returns:
            Filtered dictionary with only valid sources
        """
        validated = {}
        
        for question, results in sources.items():
            valid_results = []
            
            for result in results:
                # Basic validation checks
                if not result.content:
                    continue
                    
                if len(result.content) < 100:  # Require minimum content
                    continue
                    
                # Add source type-specific checks
                if result.source_type == "code":
                    if not result.metadata.get("stars", 0) > 10:
                        continue
                        
                elif result.source_type == "market_data":
                    if not result.metadata.get("market_cap"):
                        continue
                
                valid_results.append(result)
            
            validated[question] = valid_results
        
        return validated
