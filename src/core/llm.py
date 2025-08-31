"""LLM client factory and base classes."""
import os
from typing import Dict, Any, List, Optional
import requests
from src.utils.exceptions import APIError

class LLMClient:
    """Base class for LLM clients."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize LLM client.
        
        Args:
            config: LLM configuration
        """
        self.config = config
        self.api_key = os.getenv(config["api_key_env"])
        if not self.api_key:
            raise APIError(f"Environment variable {config['api_key_env']} not set")

    def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """Generate completion from messages.
        
        Args:
            messages: List of message dictionaries
            model: Optional model override
            temperature: Optional temperature override
            max_tokens: Optional max tokens override
            **kwargs: Additional model-specific parameters
            
        Returns:
            Completion response
        """
        raise NotImplementedError

class OpenRouterClient(LLMClient):
    """OpenRouter API client."""

    def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """Generate completion using OpenRouter API.
        
        Args:
            messages: List of message dictionaries
            model: Optional model override
            temperature: Optional temperature override
            max_tokens: Optional max tokens override
            **kwargs: Additional model-specific parameters
            
        Returns:
            Completion response
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": self.config["openrouter"]["http_referer"],
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model or self.config["default_model"],
            "messages": messages
        }
        
        if temperature is not None:
            data["temperature"] = temperature
        if max_tokens is not None:
            data["max_tokens"] = max_tokens
            
        # Add DeepSeek-specific parameters if using DeepSeek model
        if "deepseek" in (model or self.config["default_model"]):
            data.update({
                "reasoning_enabled": kwargs.get("reasoning_enabled", True),
                "top_p": kwargs.get("top_p", 0.9),  # DeepSeek's recommended top_p
                "frequency_penalty": kwargs.get("frequency_penalty", 0.1)
            })
            
        try:
            response = requests.post(
                f"{self.config['openrouter']['api_base']}/chat/completions",
                headers=headers,
                json=data,
                timeout=30  # Add timeout
            )
            
            if response.status_code != 200:
                error_msg = f"OpenRouter API call failed with status {response.status_code}"
                try:
                    error_details = response.json()
                    if isinstance(error_details, dict):
                        error_msg += f": {error_details.get('error', {}).get('message', response.text)}"
                except:
                    error_msg += f": {response.text}"
                raise APIError(error_msg)
            
            try:
                return response.json()
            except ValueError as e:
                raise APIError(f"Failed to parse OpenRouter API response: {str(e)}. Response text: {response.text[:200]}")
        except requests.RequestException as e:
            raise APIError(f"OpenRouter API request failed: {str(e)}")

class OpenAIClient(LLMClient):
    """OpenAI API client."""

    def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """Generate completion using OpenAI API.
        
        Args:
            messages: List of message dictionaries
            model: Optional model override
            temperature: Optional temperature override
            max_tokens: Optional max tokens override
            **kwargs: Additional model-specific parameters
            
        Returns:
            Completion response
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model or self.config["default_model"],
            "messages": messages
        }
        
        if temperature is not None:
            data["temperature"] = temperature
        if max_tokens is not None:
            data["max_tokens"] = max_tokens
            
        response = requests.post(
            f"{self.config['openai']['api_base']}/chat/completions",
            headers=headers,
            json=data
        )
        
        if response.status_code != 200:
            raise APIError(f"OpenAI API call failed: {response.text}")
            
        return response.json()

def create_llm_client(config: Dict[str, Any]) -> LLMClient:
    """Create LLM client based on configuration.
    
    Args:
        config: LLM configuration
        
    Returns:
        LLM client instance
    """
    provider = config["provider"].lower()
    
    if provider == "openrouter":
        return OpenRouterClient(config)
    elif provider == "openai":
        return OpenAIClient(config)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")