"""Base classes for source integrations."""

import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import requests
from pydantic import BaseModel


class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, calls: int, period: int = 60):
        """Initialize rate limiter.
        
        Args:
            calls: Number of calls allowed
            period: Time period in seconds
        """
        self.calls = calls
        self.period = period
        self.timestamps: List[float] = []
    
    def wait(self) -> None:
        """Wait if necessary to respect rate limit."""
        now = time.time()
        
        # Remove old timestamps
        self.timestamps = [ts for ts in self.timestamps 
                         if now - ts <= self.period]
        
        # Wait if at limit
        if len(self.timestamps) >= self.calls:
            sleep_time = self.timestamps[0] + self.period - now
            if sleep_time > 0:
                time.sleep(sleep_time)
            self.timestamps = self.timestamps[1:]
        
        self.timestamps.append(now)


class SourceResult(BaseModel):
    """Result from a source query."""
    title: str
    url: str
    source_type: str
    content: str
    metadata: Dict[str, Any]


class BaseSourceIntegration(ABC):
    """Base class for source integrations."""
    
    def __init__(
        self,
        base_url: str,
        rate_limit: int,
        api_key: Optional[str] = None
    ):
        """Initialize the integration.
        
        Args:
            base_url: Base URL for API
            rate_limit: Calls allowed per minute
            api_key: Optional API key
        """
        self.base_url = base_url
        self.rate_limiter = RateLimiter(rate_limit)
        self.api_key = api_key
        self.session = requests.Session()
        
        if api_key:
            self.session.headers.update(self.auth_headers)
    
    @property
    @abstractmethod
    def auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        pass
    
    def _make_request(
        self,
        endpoint: str,
        method: str = "GET",
        **kwargs: Any
    ) -> requests.Response:
        """Make an API request.
        
        Args:
            endpoint: API endpoint
            method: HTTP method
            **kwargs: Additional request arguments
            
        Returns:
            API response
        """
        self.rate_limiter.wait()
        
        url = urljoin(self.base_url, endpoint)
        response = self.session.request(method, url, **kwargs)
        response.raise_for_status()
        
        return response
    
    @abstractmethod
    def search(self, query: str) -> List[SourceResult]:
        """Search for relevant content.
        
        Args:
            query: Search query
            
        Returns:
            List of results
        """
        pass
