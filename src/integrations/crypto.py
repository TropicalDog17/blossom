"""Cryptocurrency and blockchain source integrations."""

from typing import Dict, List

from .base import BaseSourceIntegration, SourceResult


class EtherscanIntegration(BaseSourceIntegration):
    """Etherscan API integration for blockchain data."""
    
    @property
    def auth_headers(self) -> Dict[str, str]:
        return {}  # API key passed as query parameter
    
    def search(self, query: str) -> List[SourceResult]:
        """Search Etherscan for contracts and transactions.
        
        Args:
            query: Search query (address or transaction hash)
            
        Returns:
            List of results
        """
        results = []
        
        # Check if query is an address
        if len(query) == 42 and query.startswith("0x"):
            # Get contract info
            response = self._make_request(
                "",
                params={
                    "module": "contract",
                    "action": "getsourcecode",
                    "address": query,
                    "apikey": self.api_key
                }
            )
            
            contract = response.json()["result"][0]
            if contract["SourceCode"]:
                results.append(SourceResult(
                    title=f"Contract: {contract['ContractName']}",
                    url=f"https://etherscan.io/address/{query}",
                    source_type="code",
                    content=contract["SourceCode"],
                    metadata={
                        "compiler": contract["CompilerVersion"],
                        "verified": True,
                        "license": contract["License"]
                    }
                ))
        
        return results


class CoinGeckoIntegration(BaseSourceIntegration):
    """CoinGecko API integration for market data."""
    
    @property
    def auth_headers(self) -> Dict[str, str]:
        return {"X-CG-Pro-API-Key": self.api_key} if self.api_key else {}
    
    def search(self, query: str) -> List[SourceResult]:
        """Search CoinGecko for token information.
        
        Args:
            query: Search query
            
        Returns:
            List of results
        """
        # Search coins
        response = self._make_request(
            "search",
            params={"query": query}
        )
        coins = response.json()["coins"][:5]
        
        results = []
        for coin in coins:
            # Get detailed coin data
            response = self._make_request(
                f"coins/{coin['id']}"
            )
            data = response.json()
            
            results.append(SourceResult(
                title=f"{data['name']} ({data['symbol'].upper()})",
                url=f"https://www.coingecko.com/en/coins/{coin['id']}",
                source_type="market_data",
                content=str(data["description"]["en"]),
                metadata={
                    "market_cap": data["market_data"]["market_cap"],
                    "volume": data["market_data"]["total_volume"],
                    "categories": data["categories"],
                    "platforms": data["platforms"]
                }
            ))
        
        return results
