"""Configuration management for Qwen3-TTS API Server."""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Server Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 4
    API_TIMEOUT_SECONDS: int = 60
    API_MAX_CONCURRENT_REQUESTS: int = 10
    API_VERSION: str = "1.0.0"

    # Model Configuration
    MODEL_WEIGHTS_PATH: str = "./models/weights"
    MODEL_DEVICE: str = "cuda"  # "cuda" or "cpu"
    MODEL_DTYPE: str = "float16"  # "float16" or "float32"
    MODEL_UNLOAD_TIMEOUT_MINUTES: int = 30
    MODEL_AUTO_LOAD_ON_STARTUP: list = []  # List of model IDs to load on startup

    # Audio Configuration
    AUDIO_OUTPUT_PATH: str = "./outputs/synthesis"
    AUDIO_UPLOAD_PATH: str = "./uploads"
    AUDIO_MAX_FILE_SIZE_MB: int = 10
    AUDIO_CLEANUP_DAYS: int = 30
    AUDIO_SAMPLE_RATE_HZ: int = 24000
    AUDIO_CHANNELS: int = 1
    AUDIO_BIT_DEPTH: int = 16

    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/api.log"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Validation Configuration
    TEXT_MIN_LENGTH: int = 1
    TEXT_MAX_LENGTH: int = 1000
    VOICE_DESCRIPTION_MIN_LENGTH: int = 20
    VOICE_DESCRIPTION_MAX_LENGTH: int = 500
    SPEED_MIN: float = 0.5
    SPEED_MAX: float = 2.0
    SPEED_DEFAULT: float = 1.0
    TEMPERATURE_MIN: float = 0.1
    TEMPERATURE_MAX: float = 1.0
    TEMPERATURE_DEFAULT: float = 0.7

    # Supported Languages
    SUPPORTED_LANGUAGES: list = [
        "zh",  # Chinese
        "en",  # English
        "ja",  # Japanese
        "ko",  # Korean
        "de",  # German
        "fr",  # French
        "ru",  # Russian
        "pt",  # Portuguese
        "es",  # Spanish
        "it",  # Italian
    ]

    # Emotions
    SUPPORTED_EMOTIONS: list = [
        "neutral",
        "happy",
        "sad",
        "angry",
        "calm",
        "excited",
    ]

    # Model Configuration
    AVAILABLE_MODELS: dict = {
        "voice_design": {
            "id": "voice_design",
            "name": "Qwen3-TTS-12Hz-1.7B-VoiceDesign",
            "size_gb": 3.4,
            "features": ["voice_design"],
        },
        "custom_voice_large": {
            "id": "custom_voice_large",
            "name": "Qwen3-TTS-12Hz-1.7B-CustomVoice",
            "size_gb": 3.4,
            "features": ["custom_voice", "instruction_control"],
            "available_speakers": 9,
        },
        "custom_voice_small": {
            "id": "custom_voice_small",
            "name": "Qwen3-TTS-12Hz-0.6B-CustomVoice",
            "size_gb": 1.2,
            "features": ["custom_voice", "instruction_control"],
            "available_speakers": 9,
        },
        "voice_clone_large": {
            "id": "voice_clone_large",
            "name": "Qwen3-TTS-12Hz-1.7B-Base",
            "size_gb": 3.4,
            "features": ["voice_clone"],
            "max_reference_duration_seconds": 3,
        },
        "voice_clone_small": {
            "id": "voice_clone_small",
            "name": "Qwen3-TTS-12Hz-0.6B-Base",
            "size_gb": 1.2,
            "features": ["voice_clone"],
            "max_reference_duration_seconds": 3,
        },
    }

    # Available Speakers for Custom Voice
    AVAILABLE_SPEAKERS: dict = {
        "speaker_001": {
            "name": "Alex",
            "gender": "male",
            "age_approximate": "30-40",
            "accent": "neutral",
        },
        "speaker_002": {
            "name": "Emma",
            "gender": "female",
            "age_approximate": "25-35",
            "accent": "british",
        },
        "speaker_003": {
            "name": "Chen",
            "gender": "male",
            "age_approximate": "35-45",
            "accent": "mandarin",
        },
        "speaker_004": {
            "name": "Maria",
            "gender": "female",
            "age_approximate": "28-38",
            "accent": "spanish",
        },
        "speaker_005": {
            "name": "Yuki",
            "gender": "female",
            "age_approximate": "20-30",
            "accent": "japanese",
        },
        "speaker_006": {
            "name": "Min-jun",
            "gender": "male",
            "age_approximate": "25-35",
            "accent": "korean",
        },
        "speaker_007": {
            "name": "Klaus",
            "gender": "male",
            "age_approximate": "40-50",
            "accent": "german",
        },
        "speaker_008": {
            "name": "Sophie",
            "gender": "female",
            "age_approximate": "30-40",
            "accent": "french",
        },
        "speaker_009": {
            "name": "Giovanni",
            "gender": "male",
            "age_approximate": "35-45",
            "accent": "italian",
        },
    }

    class Config:
        """Pydantic configuration."""

        env_file = ".env"
        case_sensitive = True

    def get_output_dir(self) -> Path:
        """Get output directory, creating it if necessary."""
        path = Path(self.AUDIO_OUTPUT_PATH)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_upload_dir(self) -> Path:
        """Get upload directory, creating it if necessary."""
        path = Path(self.AUDIO_UPLOAD_PATH)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_model_weights_dir(self) -> Path:
        """Get model weights directory."""
        return Path(self.MODEL_WEIGHTS_PATH)

    def get_log_dir(self) -> Path:
        """Get log directory, creating it if necessary."""
        path = Path(self.LOG_FILE).parent
        path.mkdir(parents=True, exist_ok=True)
        return path


# Global settings instance
settings = Settings()
