"""Custom exception classes for Qwen3-TTS API."""


class TtsException(Exception):
    """Base exception for TTS operations."""

    def __init__(self, error_code: str, message: str, status_code: int = 500):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class ValidationException(TtsException):
    """Validation error."""

    def __init__(self, error_code: str, message: str):
        super().__init__(error_code, message, 400)


class ModelNotFoundException(TtsException):
    """Model not found error."""

    def __init__(self, model_id: str):
        super().__init__(
            "MODEL_NOT_FOUND",
            f"Model '{model_id}' not found",
            404,
        )


class ModelNotLoadedException(TtsException):
    """Model not loaded error."""

    def __init__(self, model_id: str):
        super().__init__(
            "MODEL_NOT_LOADED",
            f"Model '{model_id}' is not loaded. Try again later.",
            503,
        )


class InvalidTextException(ValidationException):
    """Invalid text error."""

    def __init__(self, message: str = "Invalid text input"):
        super().__init__("INVALID_TEXT", message)


class InvalidLanguageException(ValidationException):
    """Invalid language error."""

    def __init__(self, language: str, message: str = None):
        msg = message or f"Language '{language}' is not supported"
        super().__init__("INVALID_LANGUAGE", msg)


class InvalidVoiceDescriptionException(ValidationException):
    """Invalid voice description error."""

    def __init__(self, message: str = "Invalid voice description"):
        super().__init__("INVALID_VOICE_DESCRIPTION", message)


class InvalidSpeakerException(ValidationException):
    """Invalid speaker ID error."""

    def __init__(self, speaker_id: str):
        super().__init__(
            "INVALID_SPEAKER_ID",
            f"Speaker '{speaker_id}' not found",
        )


class InvalidVoiceCloneException(ValidationException):
    """Invalid voice clone ID error."""

    def __init__(self, clone_id: str):
        super().__init__(
            "INVALID_VOICE_CLONE_ID",
            f"Voice clone '{clone_id}' not found",
        )


class InvalidAudioFileException(ValidationException):
    """Invalid audio file error."""

    def __init__(self, message: str = "Invalid audio file"):
        super().__init__("INVALID_AUDIO_FILE", message)


class SynthesisException(TtsException):
    """Synthesis failed error."""

    def __init__(self, message: str = "Text-to-speech synthesis failed"):
        super().__init__("SYNTHESIS_FAILED", message, 500)


class FileWriteException(TtsException):
    """File write error."""

    def __init__(self, message: str = "Failed to write audio file"):
        super().__init__("FILE_WRITE_ERROR", message, 500)


class FileNotFoundException(TtsException):
    """File not found error."""

    def __init__(self, file_id: str):
        super().__init__(
            "FILE_NOT_FOUND",
            f"Audio file '{file_id}' not found",
            404,
        )


class InvalidRequestException(ValidationException):
    """Invalid request format error."""

    def __init__(self, message: str = "Invalid request format"):
        super().__init__("INVALID_REQUEST", message)


class RateLimitException(TtsException):
    """Rate limit exceeded error."""

    def __init__(self):
        super().__init__(
            "RATE_LIMITED",
            "Too many requests. Please try again later.",
            429,
        )


class InternalException(TtsException):
    """Internal server error."""

    def __init__(self, message: str = "Internal server error"):
        super().__init__("INTERNAL_ERROR", message, 500)
