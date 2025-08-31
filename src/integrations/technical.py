"""Technical documentation and code source integrations."""

import base64
from typing import Dict, List
from urllib.parse import quote_plus

from .base import BaseSourceIntegration, SourceResult


class GitHubIntegration(BaseSourceIntegration):
    """GitHub API integration for code and documentation."""
    
    @property
    def auth_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"token {self.api_key}",
            "Accept": "application/vnd.github.v3+json"
        }
    
    def search(self, query: str) -> List[SourceResult]:
        """Search GitHub repositories and documentation.
        
        Args:
            query: Search query
            
        Returns:
            List of results
        """
        # Search repositories
        response = self._make_request(
            "search/repositories",
            params={"q": query, "sort": "stars"}
        )
        repos = response.json()["items"][:5]
        
        results = []
        for repo in repos:
            # Get README content
            try:
                readme = self._make_request(
                    f"repos/{repo['full_name']}/readme"
                ).json()
                
                content = base64.b64decode(
                    readme["content"]
                ).decode("utf-8")
            except:
                content = ""
            
            results.append(SourceResult(
                title=repo["full_name"],
                url=repo["html_url"],
                source_type="code",
                content=content,
                metadata={
                    "stars": repo["stargazers_count"],
                    "language": repo["language"],
                    "description": repo["description"]
                }
            ))
        
        return results


class ReadTheDocsIntegration(BaseSourceIntegration):
    """ReadTheDocs integration for technical documentation."""
    
    @property
    def auth_headers(self) -> Dict[str, str]:
        return {"Authorization": f"Token {self.api_key}"}
    
    def search(self, query: str) -> List[SourceResult]:
        """Search ReadTheDocs documentation.
        
        Args:
            query: Search query
            
        Returns:
            List of results
        """
        response = self._make_request(
            "projects/",
            params={"search": query}
        )
        projects = response.json()["results"]
        
        results = []
        for project in projects:
            # Get latest version docs
            version = project["versions"][0]
            docs_url = f"{project['url']}/v{version}/index.html"
            
            try:
                content = self._make_request(docs_url).text
            except:
                content = ""
            
            results.append(SourceResult(
                title=project["name"],
                url=docs_url,
                source_type="documentation",
                content=content,
                metadata={
                    "version": version,
                    "language": project["language"],
                    "description": project["description"]
                }
            ))
        
        return results
