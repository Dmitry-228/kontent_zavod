import requests
from typing import Optional, Dict
from config import Config
from typing import Tuple

try:
    # Prefer official SDK if installed
    from elevenlabs import generate as el_generate, Voice as ELVoice, VoiceSettings as ELVoiceSettings, set_api_key as el_set_api_key
    HAS_ELEVENLABS_SDK = True
except Exception:
    HAS_ELEVENLABS_SDK = False


class ElevenLabsClient:
    """Client for ElevenLabs Text-to-Speech"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or Config.ELEVENLABS_API_KEY
        self.base_url = (base_url or Config.ELEVENLABS_BASE_URL or "https://api.elevenlabs.io").rstrip("/")
        if not self.api_key:
            raise ValueError("ElevenLabs API key is required")

    def _headers(self, accept_audio: bool = True) -> Dict[str, str]:
        headers = {
            "xi-api-key": self.api_key,
        }
        if accept_audio:
            headers["accept"] = "audio/mpeg"
        headers["Content-Type"] = "application/json"
        return headers

    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        model_id: Optional[str] = None,
        voice_settings: Optional[Dict] = None,
    ) -> bytes:
        """
        Generate speech MP3 bytes from text.
        """
        # SDK path (preferred)
        if HAS_ELEVENLABS_SDK:
            el_set_api_key(self.api_key)
            chosen_voice_id = voice_id or Config.ELEVENLABS_VOICE_ID or "21m00Tcm4TlvDq8ikWAM"
            model = model_id or Config.ELEVENLABS_MODEL_ID
            stability = None
            similarity = None
            try:
                stability = float(Config.ELEVENLABS_STABILITY) if Config.ELEVENLABS_STABILITY else None
            except Exception:
                stability = None
            try:
                similarity = float(Config.ELEVENLABS_SIMILARITY) if Config.ELEVENLABS_SIMILARITY else None
            except Exception:
                similarity = None
            settings_obj = None
            if voice_settings and isinstance(voice_settings, dict):
                settings_obj = ELVoiceSettings(
                    stability=voice_settings.get("stability", stability or 0.5),
                    similarity_boost=voice_settings.get("similarity_boost", similarity or 0.75),
                )
            elif stability is not None or similarity is not None:
                settings_obj = ELVoiceSettings(
                    stability=stability or 0.5,
                    similarity_boost=similarity or 0.75,
                )
            voice_obj = ELVoice(voice_id=chosen_voice_id, settings=settings_obj) if settings_obj else ELVoice(voice_id=chosen_voice_id)
            audio_bytes = el_generate(
                text=text,
                voice=voice_obj,
                model=model,
            )
            return audio_bytes

        # REST fallback
        chosen_voice_id = voice_id or Config.ELEVENLABS_VOICE_ID or "21m00Tcm4TlvDq8ikWAM"
        url = f"{self.base_url}/v1/text-to-speech/{chosen_voice_id}"
        body: Dict = {
            "text": text,
        }
        if model_id or Config.ELEVENLABS_MODEL_ID:
            body["model_id"] = model_id or Config.ELEVENLABS_MODEL_ID
        if voice_settings:
            body["voice_settings"] = voice_settings
        resp = requests.post(url, headers=self._headers(accept_audio=True), json=body, timeout=60)
        resp.raise_for_status()
        return resp.content

    def list_voices(self) -> Dict:
        url = f"{self.base_url}/v1/voices"
        resp = requests.get(url, headers=self._headers(accept_audio=False), timeout=60)
        resp.raise_for_status()
        return resp.json()


