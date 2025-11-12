import requests
from typing import List, Dict, Optional
from config import Config


class OpenRouterClient:
    """Client for interacting with OpenRouter API"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize OpenRouter client

        Args:
            api_key: OpenRouter API key (defaults to Config.OPENROUTER_API_KEY)
            model: Model to use (defaults to Config.OPENROUTER_MODEL)
        """
        self.api_key = api_key or Config.OPENROUTER_API_KEY
        self.model = model or Config.OPENROUTER_MODEL
        self.base_url = Config.OPENROUTER_BASE_URL

        if not self.api_key:
            raise ValueError("OpenRouter API key is required")

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> Dict:
        """
        Send a chat completion request to OpenRouter

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate

        Returns:
            Response dict from OpenRouter API
        """
        url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/your-repo",  # Optional
            "X-Title": "Content Factory Bot"  # Optional
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature
        }

        if max_tokens:
            payload["max_tokens"] = max_tokens

        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error making request to OpenRouter: {e}")
            raise

    def get_completion_text(self, messages: List[Dict[str, str]]) -> str:
        """
        Get just the text response from a chat completion

        Args:
            messages: List of message dicts

        Returns:
            The text content of the assistant's response
        """
        response = self.chat_completion(messages)
        return response['choices'][0]['message']['content']
