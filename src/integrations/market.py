"""Market data and financial source integrations."""

from typing import Dict, List

from .base import BaseSourceIntegration, SourceResult


class AlphaVantageIntegration(BaseSourceIntegration):
    """Alpha Vantage API integration for market data."""
    
    @property
    def auth_headers(self) -> Dict[str, str]:
        return {}  # API key passed as query parameter
    
    def search(self, query: str) -> List[SourceResult]:
        """Search Alpha Vantage for market data.
        
        Args:
            query: Search query (symbol or keyword)
            
        Returns:
            List of results
        """
        # Search for symbol
        response = self._make_request(
            "",
            params={
                "function": "SYMBOL_SEARCH",
                "keywords": query,
                "apikey": self.api_key
            }
        )
        matches = response.json()["bestMatches"][:5]
        
        results = []
        for match in matches:
            # Get detailed data
            response = self._make_request(
                "",
                params={
                    "function": "OVERVIEW",
                    "symbol": match["1. symbol"],
                    "apikey": self.api_key
                }
            )
            data = response.json()
            
            results.append(SourceResult(
                title=f"{data['Name']} ({data['Symbol']})",
                url=f"https://www.alphavantage.co/query?symbol={data['Symbol']}",
                source_type="market_data",
                content=data["Description"],
                metadata={
                    "sector": data["Sector"],
                    "industry": data["Industry"],
                    "market_cap": data["MarketCapitalization"],
                    "pe_ratio": data["PERatio"]
                }
            ))
        
        return results


class DefiLlamaIntegration(BaseSourceIntegration):
    """DeFi Llama API integration for DeFi protocol data."""
    
    @property
    def auth_headers(self) -> Dict[str, str]:
        return {}  # No authentication required
    
    def search(self, query: str) -> List[SourceResult]:
        """Search DeFi Llama for protocol information.
        
        Args:
            query: Search query
            
        Returns:
            List of results
        """
        # Get all protocols
        response = self._make_request("protocols")
        protocols = response.json()
        
        # Filter by query
        matches = [
            p for p in protocols
            if query.lower() in p["name"].lower()
        ][:5]
        
        results = []
        for protocol in matches:
            # Get detailed protocol data
            response = self._make_request(
                f"protocol/{protocol['slug']}"
            )
            data = response.json()
            
            results.append(SourceResult(
                title=protocol["name"],
                url=f"https://defillama.com/protocol/{protocol['slug']}",
                source_type="market_data",
                content=data["description"],
                metadata={
                    "tvl": data["tvl"],
                    "chains": data["chains"],
                    "category": data["category"],
                    "audit_links": data.get("audit_links", [])
                }
            ))
        
        return results
