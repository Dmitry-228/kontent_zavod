import requests
from typing import Dict, Optional
from config import Config


class HeyGenClient:
    """Client for interacting with HeyGen API"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize HeyGen client

        Args:
            api_key: HeyGen API key (defaults to Config.HEYGEN_API_KEY)
        """
        self.api_key = api_key or Config.HEYGEN_API_KEY
        self.base_url = Config.HEYGEN_BASE_URL

        if not self.api_key:
            raise ValueError("HeyGen API key is required")

    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests"""
        return {
            "X-Api-Key": self.api_key,
            "Content-Type": "application/json"
        }

    def create_video(
        self,
        text: str,
        avatar_id: Optional[str] = None,
        voice_id: Optional[str] = None
    ) -> Dict:
        """
        Create a video with HeyGen

        Args:
            text: Text for the avatar to speak
            avatar_id: ID of the avatar to use
            voice_id: ID of the voice to use

        Returns:
            Response dict from HeyGen API
        """
        url = f"{self.base_url}/video.generate"

        payload = {
            "video_inputs": [{
                "character": {
                    "type": "avatar",
                    "avatar_id": avatar_id or "default"
                },
                "voice": {
                    "type": "text",
                    "input_text": text,
                    "voice_id": voice_id or "default"
                }
            }]
        }

        try:
            response = requests.post(url, json=payload, headers=self._get_headers())
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error making request to HeyGen: {e}")
            raise

    def get_video_status(self, video_id: str) -> Dict:
        """
        Get the status of a video generation

        Args:
            video_id: ID of the video

        Returns:
            Status response from HeyGen API
        """
        url = f"{self.base_url}/video_status.get"

        params = {"video_id": video_id}

        try:
            response = requests.get(url, params=params, headers=self._get_headers())
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting video status: {e}")
            raise

    def list_avatars(self) -> Dict:
        """
        List available avatars

        Returns:
            List of avatars from HeyGen API
        """
        url = f"{self.base_url}/avatar.list"

        try:
            response = requests.get(url, headers=self._get_headers())
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error listing avatars: {e}")
            raise

    def list_voices(self) -> Dict:
        """
        List available voices

        Returns:
            List of voices from HeyGen API
        """
        url = f"{self.base_url}/voice.list"

        try:
            response = requests.get(url, headers=self._get_headers())
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error listing voices: {e}")
            raise
