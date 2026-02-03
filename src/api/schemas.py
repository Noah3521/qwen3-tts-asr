"""Pydantic models for API request/response validation."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, ConfigDict
from src.config import settings


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Health status")
    timestamp: datetime = Field(..., description="Response timestamp")
    version: str = Field(..., description="API version")


class ModelInfo(BaseModel):
    """Model information."""

    id: str = Field(..., description="Model ID")
    name: str = Field(..., description="Model name")
    size_gb: float = Field(..., description="Model size in GB")
    loaded: bool = Field(..., description="Whether model is loaded")
    languages: List[str] = Field(..., description="Supported languages")
    features: List[str] = Field(..., description="Model features")
    available_speakers: Optional[int] = Field(None, description="Number of available speakers")
    max_reference_duration_seconds: Optional[int] = Field(
        None, description="Max reference duration for voice cloning"
    )


class ModelsResponse(BaseModel):
    """Models list response."""

    models: List[ModelInfo] = Field(..., description="List of available models")


class VoiceDesignRequest(BaseModel):
    """Voice design synthesis request."""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(..., min_length=1, max_length=1000, description="Text to synthesize")
    language: str = Field(..., description="Language code")
    voice_description: str = Field(
        ...,
        min_length=20,
        max_length=500,
        description="Natural language description of desired voice",
    )
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speed multiplier")
    temperature: float = Field(
        default=0.7, ge=0.1, le=1.0, description="Voice variation control"
    )
    model_id: str = Field(default="voice_design", description="Model to use")

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {v}")
        return v.lower()


class VoiceDesignResponse(BaseModel):
    """Voice design synthesis response."""

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    duration_seconds: float = Field(..., description="Audio duration in seconds")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    synthesis_time_ms: float = Field(..., description="Synthesis time in milliseconds")
    request_id: str = Field(..., description="Unique request ID")


class CustomVoiceRequest(BaseModel):
    """Custom voice synthesis request."""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(..., min_length=1, max_length=1000, description="Text to synthesize")
    language: str = Field(..., description="Language code")
    speaker_id: str = Field(..., description="Speaker preset ID")
    speaker_instruction: Optional[str] = Field(
        None, max_length=500, description="Instructions for voice control"
    )
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speed multiplier")
    emotion: str = Field(default="neutral", description="Emotional tone")
    model_id: str = Field(default="custom_voice_large", description="Model to use")

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {v}")
        return v.lower()

    @field_validator("emotion")
    @classmethod
    def validate_emotion(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_EMOTIONS:
            raise ValueError(f"Unsupported emotion: {v}")
        return v.lower()


class CustomVoiceResponse(BaseModel):
    """Custom voice synthesis response."""

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    duration_seconds: float = Field(..., description="Audio duration in seconds")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    speaker_used: str = Field(..., description="Speaker ID used")
    synthesis_time_ms: float = Field(..., description="Synthesis time in milliseconds")
    request_id: str = Field(..., description="Unique request ID")


class SpeakerInfo(BaseModel):
    """Speaker information."""

    speaker_id: str = Field(..., description="Speaker ID")
    name: str = Field(..., description="Speaker name")
    gender: str = Field(..., description="Speaker gender")
    age_approximate: str = Field(..., description="Approximate age range")
    accent: str = Field(..., description="Speaker accent/tone")
    sample_audio_path: Optional[str] = Field(None, description="Path to sample audio")


class SpeakersResponse(BaseModel):
    """Speakers list response."""

    speakers: List[SpeakerInfo] = Field(..., description="List of available speakers")


class VoiceCloneUploadResponse(BaseModel):
    """Voice clone upload response."""

    status: str = Field(..., description="Response status")
    upload_id: str = Field(..., description="Upload ID")
    file_path: str = Field(..., description="Path to uploaded file")
    duration_seconds: float = Field(..., description="Audio duration")
    message: str = Field(..., description="Response message")


class VoiceCloneCreatePromptRequest(BaseModel):
    """Voice clone prompt creation request."""

    model_config = ConfigDict(str_strip_whitespace=True)

    reference_audio_path: str = Field(..., description="Path to reference audio file")
    speaker_name: str = Field(..., description="Name for cloned voice")
    language: str = Field(..., description="Language code")
    model_id: str = Field(default="voice_clone_large", description="Model to use")

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {v}")
        return v.lower()


class VoiceCloneCreatePromptResponse(BaseModel):
    """Voice clone prompt creation response."""

    status: str = Field(..., description="Response status")
    voice_clone_id: str = Field(..., description="Voice clone ID")
    speaker_name: str = Field(..., description="Speaker name")
    reference_duration_seconds: float = Field(..., description="Reference audio duration")
    created_at: datetime = Field(..., description="Creation timestamp")
    message: str = Field(..., description="Response message")


class VoiceCloneSynthesisRequest(BaseModel):
    """Voice clone synthesis request."""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(..., min_length=1, max_length=1000, description="Text to synthesize")
    language: str = Field(..., description="Language code")
    voice_clone_id: str = Field(..., description="Voice clone ID")
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speed multiplier")
    emotion: str = Field(default="neutral", description="Emotional tone")
    model_id: str = Field(default="voice_clone_large", description="Model to use")

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {v}")
        return v.lower()

    @field_validator("emotion")
    @classmethod
    def validate_emotion(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_EMOTIONS:
            raise ValueError(f"Unsupported emotion: {v}")
        return v.lower()


class VoiceCloneSynthesisResponse(BaseModel):
    """Voice clone synthesis response."""

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    duration_seconds: float = Field(..., description="Audio duration")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    voice_clone_id: str = Field(..., description="Voice clone ID used")
    synthesis_time_ms: float = Field(..., description="Synthesis time in milliseconds")
    request_id: str = Field(..., description="Unique request ID")


class AudioFileInfo(BaseModel):
    """Audio file information."""

    audio_id: str = Field(..., description="Audio file ID")
    filename: str = Field(..., description="Filename")
    path: str = Field(..., description="Full file path")
    size_bytes: int = Field(..., description="File size in bytes")
    duration_seconds: float = Field(..., description="Audio duration")
    created_at: datetime = Field(..., description="Creation timestamp")
    synthesis_type: Optional[str] = Field(None, description="Type of synthesis")
    speaker_id: Optional[str] = Field(None, description="Speaker ID if applicable")
    clone_id: Optional[str] = Field(None, description="Clone ID if applicable")


class AudioListResponse(BaseModel):
    """Audio files list response."""

    total_files: int = Field(..., description="Total number of files")
    total_size_mb: float = Field(..., description="Total size in MB")
    files: List[AudioFileInfo] = Field(..., description="List of audio files")


class DeleteAudioResponse(BaseModel):
    """Audio deletion response."""

    status: str = Field(..., description="Response status")
    message: str = Field(..., description="Response message")


class ErrorResponse(BaseModel):
    """Error response."""

    status: str = Field(default="error", description="Response status")
    error_code: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Error details")
    request_id: str = Field(..., description="Unique request ID")
