import requests
from typing import Dict, Optional, List, Tuple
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
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

    def _candidate_urls(self, relative_paths: List[str]) -> List[str]:
        """
        Build a list of candidate URLs to try, covering base URL + v1/v2 variations and legacy endpoints.
        """
        base = (self.base_url or "").rstrip("/")
        candidates: List[str] = []
        for rel in relative_paths:
            rel = rel.lstrip("/")
            if base:
                candidates.append(f"{base}/{rel}")
                # Try swapping version if base contains /v1 or /v2
                if "/v1" in base:
                    candidates.append(f"{base.replace('/v1', '/v2')}/{rel}")
                if "/v2" in base:
                    candidates.append(f"{base.replace('/v2', '/v1')}/{rel}")
            # Always try absolute defaults as well
            candidates.append(f"https://api.heygen.com/v2/{rel}")
            candidates.append(f"https://api.heygen.com/v1/{rel}")
        # Preserve order but remove duplicates
        seen = set()
        unique: List[str] = []
        for url in candidates:
            if url not in seen:
                seen.add(url)
                unique.append(url)
        return unique

    def _post_with_fallback(self, relative_paths: List[str], json: Dict) -> Tuple[Dict, str]:
        """
        Try POST against multiple candidate paths until one succeeds (non-404).
        Returns the JSON and the URL used.
        """
        last_error: Optional[requests.exceptions.RequestException] = None
        last_response: Optional[requests.Response] = None
        for url in self._candidate_urls(relative_paths):
            try:
                resp = requests.post(url, json=json, headers=self._get_headers(), timeout=60)
                # If 404, try next path; for other errors, raise
                if resp.status_code == 404:
                    last_response = resp
                    continue
                resp.raise_for_status()
                return resp.json(), url
            except requests.exceptions.HTTPError as e:
                # For HTTP errors other than 404, stop early (likely auth/validation)
                if getattr(e.response, "status_code", None) == 404:
                    last_response = e.response
                    continue
                last_error = e
                break
            except requests.exceptions.RequestException as e:
                last_error = e
                break
        if last_error:
            raise last_error
        if last_response is not None:
            raise requests.exceptions.HTTPError(
                f"All candidate endpoints returned 404. Last URL: {last_response.url} "
                f"status={last_response.status_code} body={last_response.text}"
            )
        raise requests.exceptions.RequestException("No endpoints attempted")

    def _get_with_fallback(self, relative_paths: List[str], params: Optional[Dict] = None) -> Tuple[Dict, str]:
        """
        Try GET against multiple candidate paths until one succeeds (non-404).
        Returns the JSON and the URL used.
        """
        last_error: Optional[requests.exceptions.RequestException] = None
        last_response: Optional[requests.Response] = None
        for url in self._candidate_urls(relative_paths):
            try:
                resp = requests.get(url, params=params, headers=self._get_headers(), timeout=60)
                if resp.status_code == 404:
                    last_response = resp
                    continue
                resp.raise_for_status()
                return resp.json(), url
            except requests.exceptions.HTTPError as e:
                if getattr(e.response, "status_code", None) == 404:
                    last_response = e.response
                    continue
                last_error = e
                break
            except requests.exceptions.RequestException as e:
                last_error = e
                break
        if last_error:
            raise last_error
        if last_response is not None:
            raise requests.exceptions.HTTPError(
                f"All candidate endpoints returned 404. Last URL: {last_response.url} "
                f"status={last_response.status_code} body={last_response.text}"
            )
        raise requests.exceptions.RequestException("No endpoints attempted")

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
        # Candidate endpoints for create video across API variants
        # If a full override URL is provided, try it first
        override = (Config.HEYGEN_CREATE_URL or "").strip()
        if override:
            override = override.strip()
        candidate_paths = [
            "videos",             # v2 create video
            "videos/generate",    # alt REST style
            "video/generate",     # REST style
            "video.generate",     # legacy
        ]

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
            if override:
                try:
                    resp = requests.post(
                        override, json=payload, headers=self._get_headers(), timeout=60
                    )
                    if resp.status_code != 404:
                        resp.raise_for_status()
                        return resp.json()
                except requests.exceptions.RequestException:
                    # Fall back to candidates
                    pass
            data, used_url = self._post_with_fallback(candidate_paths, json=payload)
            return data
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
        override = (Config.HEYGEN_STATUS_URL or "").strip()
        candidate_paths = [
            f"videos/{video_id}", # v2 resource path
            "video/status",       # REST style
            "video_status.get",   # legacy
        ]
        params = {"video_id": video_id}
        try:
            if override:
                # Replace placeholder if present
                url_try = override.replace("{video_id}", video_id)
                try:
                    resp = requests.get(url_try, params=params, headers=self._get_headers(), timeout=60)
                    if resp.status_code != 404:
                        resp.raise_for_status()
                        return resp.json()
                except requests.exceptions.RequestException:
                    pass
            data, used_url = self._get_with_fallback(candidate_paths, params=params)
            return data
        except requests.exceptions.RequestException as e:
            print(f"Error getting video status: {e}")
            raise

    def list_avatars(self) -> Dict:
        """
        List available avatars

        Returns:
            List of avatars from HeyGen API
        """
        override = (Config.HEYGEN_AVATARS_URL or "").strip()
        candidate_paths = [
            "avatars",
            "avatar.list",
        ]
        try:
            if override:
                url_try = override if override.startswith("http") else f"{self.base_url.rstrip('/')}/{override.lstrip('/')}"
                try:
                    resp = requests.get(url_try, headers=self._get_headers(), timeout=60)
                    if resp.status_code != 404:
                        resp.raise_for_status()
                        return resp.json()
                except requests.exceptions.RequestException:
                    pass
            data, used_url = self._get_with_fallback(candidate_paths)
            return data
        except requests.exceptions.RequestException as e:
            print(f"Error listing avatars: {e}")
            raise

    def list_voices(self) -> Dict:
        """
        List available voices

        Returns:
            List of voices from HeyGen API
        """
        override = (Config.HEYGEN_VOICES_URL or "").strip()
        candidate_paths = [
            "voices",
            "voice.list",
        ]
        try:
            if override:
                url_try = override if override.startswith("http") else f"{self.base_url.rstrip('/')}/{override.lstrip('/')}"
                try:
                    resp = requests.get(url_try, headers=self._get_headers(), timeout=60)
                    if resp.status_code != 404:
                        resp.raise_for_status()
                        return resp.json()
                except requests.exceptions.RequestException:
                    pass
            data, used_url = self._get_with_fallback(candidate_paths)
            return data
        except requests.exceptions.RequestException as e:
            print(f"Error listing voices: {e}")
            raise

    # === Template-based APIs (V2) ===
    def list_templates(self) -> Dict:
        """
        List available templates (V2)
        """
        candidate_paths = ["templates"]
        try:
            data, used_url = self._get_with_fallback(candidate_paths)
            return data
        except requests.exceptions.RequestException as e:
            print(f"Error listing templates: {e}")
            raise

    def get_template(self, template_id: str) -> Dict:
        """
        Get template details (variables etc.) (V2)
        """
        candidate_paths = [f"template/{template_id}"]
        try:
            data, used_url = self._get_with_fallback(candidate_paths)
            return data
        except requests.exceptions.RequestException as e:
            print(f"Error getting template: {e}")
            raise

    def generate_from_template(
        self,
        template_id: str,
        variables_payload: Dict,
        title: Optional[str] = None,
        caption: bool = False
    ) -> Dict:
        """
        Generate video from template (V2)
        variables_payload: dict mapping variable name -> full variable object:
            {
              "name": "...",
              "type": "text" | "image" | ...,
              "properties": { "content": "...", ... }
            }
        """
        candidate_paths = [f"template/{template_id}/generate"]
        body: Dict = {
            "caption": caption,
            "variables": variables_payload
        }
        if title:
            body["title"] = title
        try:
            data, used_url = self._post_with_fallback(candidate_paths, json=body)
            return data
        except requests.exceptions.RequestException as e:
            print(f"Error generating from template: {e}")
            raise
