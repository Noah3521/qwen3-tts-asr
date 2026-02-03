"""Input validation utilities for Qwen3-TTS API."""
from typing import Tuple, Optional, List
from src.config import settings


class ValidationError(Exception):
    """Base validation error."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def validate_text(text: str) -> Tuple[bool, Optional[str]]:
    """
    Validate text input for synthesis.

    Args:
        text: Text to synthesize

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not text:
        return False, "Text cannot be empty"

    if len(text) > settings.TEXT_MAX_LENGTH:
        return False, f"Text exceeds maximum length of {settings.TEXT_MAX_LENGTH} characters"

    return True, None


def validate_language(language: str) -> Tuple[bool, Optional[str]]:
    """
    Validate language code.

    Args:
        language: Language code to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    normalized = language.strip().lower()

    if normalized not in settings.SUPPORTED_LANGUAGES:
        supported = ", ".join(settings.SUPPORTED_LANGUAGES)
        return False, f"Language '{language}' not supported. Supported: {supported}"

    return True, None


def normalize_language(language: str) -> str:
    """Normalize language code to lowercase."""
    return language.strip().lower()


def validate_voice_description(description: str) -> Tuple[bool, Optional[str]]:
    """
    Validate voice description for voice_design model.

    Args:
        description: Natural language description of desired voice

    Returns:
        Tuple of (is_valid, error_message)
    """
    if len(description) < settings.VOICE_DESCRIPTION_MIN_LENGTH:
        return (
            False,
            f"Voice description too short. Minimum {settings.VOICE_DESCRIPTION_MIN_LENGTH} characters.",
        )

    if len(description) > settings.VOICE_DESCRIPTION_MAX_LENGTH:
        return (
            False,
            f"Voice description exceeds maximum length of {settings.VOICE_DESCRIPTION_MAX_LENGTH} characters.",
        )

    return True, None


def validate_speed(speed: float) -> Tuple[bool, Optional[str]]:
    """
    Validate speed parameter.

    Args:
        speed: Speed multiplier (0.5-2.0)

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        speed_val = float(speed)
    except (ValueError, TypeError):
        return False, "Speed must be a number"

    if speed_val < settings.SPEED_MIN or speed_val > settings.SPEED_MAX:
        return (
            False,
            f"Speed must be between {settings.SPEED_MIN} and {settings.SPEED_MAX}",
        )

    return True, None


def validate_temperature(temperature: float) -> Tuple[bool, Optional[str]]:
    """
    Validate temperature parameter.

    Args:
        temperature: Temperature value (0.1-1.0)

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        temp_val = float(temperature)
    except (ValueError, TypeError):
        return False, "Temperature must be a number"

    if temp_val < settings.TEMPERATURE_MIN or temp_val > settings.TEMPERATURE_MAX:
        return (
            False,
            f"Temperature must be between {settings.TEMPERATURE_MIN} and {settings.TEMPERATURE_MAX}",
        )

    return True, None


def validate_speaker_id(speaker_id: str) -> Tuple[bool, Optional[str]]:
    """
    Validate speaker ID for custom_voice model.

    Args:
        speaker_id: Speaker ID to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if speaker_id not in settings.AVAILABLE_SPEAKERS:
        available = ", ".join(settings.AVAILABLE_SPEAKERS.keys())
        return (
            False,
            f"Speaker '{speaker_id}' not found. Available speakers: {available}",
        )

    return True, None


def validate_emotion(emotion: str) -> Tuple[bool, Optional[str]]:
    """
    Validate emotion parameter.

    Args:
        emotion: Emotion to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    normalized = emotion.strip().lower()

    if normalized not in settings.SUPPORTED_EMOTIONS:
        supported = ", ".join(settings.SUPPORTED_EMOTIONS)
        return False, f"Emotion '{emotion}' not supported. Supported: {supported}"

    return True, None


def validate_model_id(model_id: str) -> Tuple[bool, Optional[str]]:
    """
    Validate model ID.

    Args:
        model_id: Model ID to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if model_id not in settings.AVAILABLE_MODELS:
        available = ", ".join(settings.AVAILABLE_MODELS.keys())
        return False, f"Model '{model_id}' not found. Available: {available}"

    return True, None


def get_voice_description_warnings(description: str) -> List[str]:
    """
    Get warnings about voice description specificity.

    Args:
        description: Voice description text

    Returns:
        List of warning messages
    """
    warnings = []
    desc_lower = description.lower()

    # Check for specific attributes
    if not any(
        word in desc_lower for word in ["male", "female", "woman", "man", "boy", "girl"]
    ):
        warnings.append("Please specify gender (male/female/neutral)")

    if not any(
        word in desc_lower
        for word in [
            "young",
            "old",
            "elderly",
            "teenager",
            "adult",
            "middle-aged",
            "age",
        ]
    ):
        warnings.append("Please specify age range or generation")

    if not any(
        word in desc_lower
        for word in [
            "accent",
            "american",
            "british",
            "australian",
            "indian",
            "french",
            "spanish",
            "chinese",
            "japanese",
        ]
    ):
        warnings.append("Consider specifying accent or regional characteristics")

    if not any(
        word in desc_lower
        for word in [
            "happy",
            "sad",
            "calm",
            "excited",
            "angry",
            "friendly",
            "professional",
            "casual",
            "formal",
        ]
    ):
        warnings.append("Consider specifying emotional tone or speaking style")

    return warnings
