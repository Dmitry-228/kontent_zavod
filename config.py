import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Configuration class for API keys and settings"""

    # Telegram Bot Configuration
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

    # OpenRouter Configuration (основной)
    OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
    OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'anthropic/claude-3.5-sonnet')
    OPENROUTER_BASE_URL = 'https://openrouter.ai/api/v1'
    # Preferred ChatGPT model via OpenRouter (for text post generation)
    OPENROUTER_CHATGPT_MODEL = os.getenv('OPENROUTER_CHATGPT_MODEL', 'openai/gpt-4o-mini')
    # Additional text generation models
    OPENROUTER_DEEPSEEK_MODEL = os.getenv('OPENROUTER_DEEPSEEK_MODEL', 'deepseek/deepseek-chat')
    OPENROUTER_GROK_MODEL = os.getenv('OPENROUTER_GROK_MODEL', 'x-ai/grok-4')

    # OpenAI Configuration (опционально)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')

    # HeyGen Configuration
    HEYGEN_API_KEY = os.getenv('HEYGEN_API_KEY')
    HEYGEN_BASE_URL = os.getenv('HEYGEN_BASE_URL', 'https://api.heygen.com/v2')
    # Optional endpoint overrides (can be full URLs or relative paths)
    HEYGEN_CREATE_URL = os.getenv('HEYGEN_CREATE_URL')  # e.g., https://api.heygen.com/v2/videos
    HEYGEN_STATUS_URL = os.getenv('HEYGEN_STATUS_URL')  # e.g., https://api.heygen.com/v2/videos/{video_id}
    HEYGEN_AVATARS_URL = os.getenv('HEYGEN_AVATARS_URL')  # e.g., /v2/avatars
    HEYGEN_VOICES_URL = os.getenv('HEYGEN_VOICES_URL')    # e.g., /v2/voices
    # Template-based generation (V2)
    HEYGEN_TEMPLATE_ID = os.getenv('HEYGEN_TEMPLATE_ID')
    HEYGEN_TEMPLATE_VAR = os.getenv('HEYGEN_TEMPLATE_VAR')  # preferred text variable to fill (optional)
    HEYGEN_TEMPLATE_CAPTION = os.getenv('HEYGEN_TEMPLATE_CAPTION', 'false').lower() == 'true'
    HEYGEN_DISABLE_TEMPLATE = os.getenv('HEYGEN_DISABLE_TEMPLATE', 'false').lower() == 'true'
    # Optional defaults for non-template fallback
    HEYGEN_AVATAR_ID = os.getenv('HEYGEN_AVATAR_ID')  # optional avatar for fallback
    HEYGEN_VOICE_ID = os.getenv('HEYGEN_VOICE_ID')    # optional voice for fallback
    # Optional advanced creation settings (align with your working notebook)
    HEYGEN_TEST = os.getenv('HEYGEN_TEST', '').lower() == 'true'
    HEYGEN_ASPECT_RATIO = os.getenv('HEYGEN_ASPECT_RATIO')  # e.g., "16:9"
    HEYGEN_DIM_WIDTH = os.getenv('HEYGEN_DIM_WIDTH')  # e.g., "720" (string -> int later)
    HEYGEN_DIM_HEIGHT = os.getenv('HEYGEN_DIM_HEIGHT')  # e.g., "480"
    HEYGEN_BACKGROUND_COLOR = os.getenv('HEYGEN_BACKGROUND_COLOR')  # e.g., "#008000"
    HEYGEN_AVATAR_STYLE = os.getenv('HEYGEN_AVATAR_STYLE')  # e.g., "normal"
    # Force v2-only endpoints (do not try legacy v1)
    HEYGEN_STRICT_V2 = os.getenv('HEYGEN_STRICT_V2', 'false').lower() == 'true'
    # Status polling configuration
    _attempts_raw = os.getenv('HEYGEN_STATUS_MAX_ATTEMPTS', '60')
    HEYGEN_STATUS_MAX_ATTEMPTS = int(_attempts_raw) if _attempts_raw.isdigit() else 60
    _interval_raw = os.getenv('HEYGEN_STATUS_INTERVAL_SEC', '5')
    HEYGEN_STATUS_INTERVAL_SEC = int(_interval_raw) if _interval_raw.isdigit() else 5
    # Which prompt section to use for HeyGen text: 'video' or 'audio'
    HEYGEN_TEXT_SOURCE = os.getenv('HEYGEN_TEXT_SOURCE', 'video').strip().lower()
    # Retries for HeyGen API (handle 429/503)
    _rmax = os.getenv('HEYGEN_RETRY_MAX_ATTEMPTS', '3')
    HEYGEN_RETRY_MAX_ATTEMPTS = int(_rmax) if _rmax.isdigit() else 3
    _rbase = os.getenv('HEYGEN_RETRY_BASE_MS', '1000')
    HEYGEN_RETRY_BASE_MS = int(_rbase) if _rbase.isdigit() else 1000
    _rmaxd = os.getenv('HEYGEN_RETRY_MAX_MS', '8000')
    HEYGEN_RETRY_MAX_MS = int(_rmaxd) if _rmaxd.isdigit() else 8000

    # ElevenLabs Configuration (TTS)
    ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY')
    ELEVENLABS_BASE_URL = os.getenv('ELEVENLABS_BASE_URL', 'https://api.elevenlabs.io')
    ELEVENLABS_VOICE_ID = os.getenv('ELEVENLABS_VOICE_ID')  # e.g., 21m00Tcm4TlvDq8ikWAM
    ELEVENLABS_MODEL_ID = os.getenv('ELEVENLABS_MODEL_ID', 'eleven_multilingual_v2')
    ELEVENLABS_STABILITY = os.getenv('ELEVENLABS_STABILITY')  # optional float as string
    ELEVENLABS_SIMILARITY = os.getenv('ELEVENLABS_SIMILARITY')  # optional float as string

    @staticmethod
    def validate():
        """Validate that all required API keys are present"""
        if not Config.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN is not set in environment variables")
        if not Config.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY is not set in environment variables")
        return True

    @staticmethod
    def validate_full():
        """Validate all API keys including optional ones"""
        Config.validate()
        if not Config.HEYGEN_API_KEY:
            raise ValueError("HEYGEN_API_KEY is not set in environment variables")
        return True
