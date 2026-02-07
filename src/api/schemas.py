"""Pydantic models for API request/response validation."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, ConfigDict
from src.config import settings


class CharTimestamp(BaseModel):
    """Single character/word timestamp."""

    char: str = Field(..., description="Character or word unit")
    start_time: float = Field(..., description="Start time in seconds")
    end_time: float = Field(..., description="End time in seconds")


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

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "text": "안녕하세요, 반갑습니다.",
                    "language": "ko",
                    "voice_description": "A warm female voice with clear pronunciation and moderate pace.",
                    "speed": 1.0,
                    "temperature": 0.7,
                    "model_id": "voice_design",
                    "return_timestamps": True,
                }
            ]
        },
    )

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
    return_timestamps: bool = Field(
        default=False, description="Return character-level timestamps"
    )

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if v.lower() not in settings.SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {v}")
        return v.lower()


class VoiceDesignResponse(BaseModel):
    """Voice design synthesis response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "audio_path": "outputs/synthesis/voice_design_20260207_abc123.wav",
                    "duration_seconds": 2.5,
                    "sample_rate_hz": 24000,
                    "synthesis_time_ms": 340.5,
                    "request_id": "a1b2c3d4e5f6",
                    "timestamps": [
                        {"char": "안", "start_time": 0.1, "end_time": 0.3},
                        {"char": "녕", "start_time": 0.3, "end_time": 0.5},
                    ],
                }
            ]
        },
    )

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    duration_seconds: float = Field(..., description="Audio duration in seconds")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    synthesis_time_ms: float = Field(..., description="Synthesis time in milliseconds")
    request_id: str = Field(..., description="Unique request ID")
    timestamps: Optional[List[CharTimestamp]] = Field(
        None, description="Character-level timestamps"
    )


class CustomVoiceRequest(BaseModel):
    """Custom voice synthesis request."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "text": "Hello, welcome to our service.",
                    "language": "en",
                    "speaker_id": "speaker_001",
                    "speed": 1.0,
                    "emotion": "neutral",
                    "model_id": "custom_voice_large",
                    "return_timestamps": False,
                }
            ]
        },
    )

    text: str = Field(..., min_length=1, max_length=1000, description="Text to synthesize")
    language: str = Field(..., description="Language code")
    speaker_id: str = Field(..., description="Speaker preset ID")
    speaker_instruction: Optional[str] = Field(
        None, max_length=500, description="Instructions for voice control"
    )
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speed multiplier")
    emotion: str = Field(default="neutral", description="Emotional tone")
    model_id: str = Field(default="custom_voice_large", description="Model to use")
    return_timestamps: bool = Field(
        default=False, description="Return character-level timestamps"
    )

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

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "audio_path": "outputs/synthesis/custom_voice_20260207_def456.wav",
                    "duration_seconds": 3.0,
                    "sample_rate_hz": 24000,
                    "speaker_used": "speaker_001",
                    "synthesis_time_ms": 280.2,
                    "request_id": "d4e5f6a7b8c9",
                    "timestamps": None,
                }
            ]
        },
    )

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    duration_seconds: float = Field(..., description="Audio duration in seconds")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    speaker_used: str = Field(..., description="Speaker ID used")
    synthesis_time_ms: float = Field(..., description="Synthesis time in milliseconds")
    request_id: str = Field(..., description="Unique request ID")
    timestamps: Optional[List[CharTimestamp]] = Field(
        None, description="Character-level timestamps"
    )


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

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "text": "こんにちは、世界。",
                    "language": "ja",
                    "voice_clone_id": "clone_abc12345",
                    "speed": 1.0,
                    "emotion": "neutral",
                    "model_id": "voice_clone_large",
                    "return_timestamps": True,
                }
            ]
        },
    )

    text: str = Field(..., min_length=1, max_length=1000, description="Text to synthesize")
    language: str = Field(..., description="Language code")
    voice_clone_id: str = Field(..., description="Voice clone ID")
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speed multiplier")
    emotion: str = Field(default="neutral", description="Emotional tone")
    model_id: str = Field(default="voice_clone_large", description="Model to use")
    return_timestamps: bool = Field(
        default=False, description="Return character-level timestamps"
    )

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

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "audio_path": "outputs/synthesis/voice_clone_20260207_ghi789.wav",
                    "duration_seconds": 2.0,
                    "sample_rate_hz": 24000,
                    "voice_clone_id": "clone_abc12345",
                    "synthesis_time_ms": 450.1,
                    "request_id": "g7h8i9j0k1l2",
                    "timestamps": None,
                }
            ]
        },
    )

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    duration_seconds: float = Field(..., description="Audio duration")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    voice_clone_id: str = Field(..., description="Voice clone ID used")
    synthesis_time_ms: float = Field(..., description="Synthesis time in milliseconds")
    request_id: str = Field(..., description="Unique request ID")
    timestamps: Optional[List[CharTimestamp]] = Field(
        None, description="Character-level timestamps"
    )


class AllInOneRequest(BaseModel):
    """All-in-one TTS + SRT synthesis request.

    Exactly one of voice_description, speaker_id, or voice_clone_id
    must be provided to determine the synthesis mode.
    """

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "text": "안녕하세요",
                    "language": "ko",
                    "voice_description": "A warm female voice with clear pronunciation.",
                    "speed": 1.0,
                    "temperature": 0.7,
                    "emotion": "neutral",
                }
            ]
        },
    )

    text: str = Field(..., min_length=1, max_length=1000, description="Text to synthesize")
    language: str = Field(..., description="Language code")
    voice_description: Optional[str] = Field(
        None,
        min_length=20,
        max_length=500,
        description="Voice description (selects voice_design mode)",
    )
    speaker_id: Optional[str] = Field(
        None, description="Speaker preset ID (selects custom_voice mode)"
    )
    voice_clone_id: Optional[str] = Field(
        None, description="Voice clone ID (selects voice_clone mode)"
    )
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speed multiplier")
    temperature: float = Field(
        default=0.7, ge=0.1, le=1.0, description="Voice variation control"
    )
    emotion: str = Field(default="neutral", description="Emotional tone")
    model_id: Optional[str] = Field(
        None, description="Model to use (auto-selected when None)"
    )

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


class AllInOneResponse(BaseModel):
    """All-in-one TTS + SRT synthesis response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "audio_path": "outputs/synthesis/all_in_one_20260207_xyz123.wav",
                    "srt_path": "outputs/srt/all_in_one_20260207_xyz123.srt",
                    "srt_content": "1\n00:00:00,100 --> 00:00:00,300\n안\n\n2\n00:00:00,300 --> 00:00:00,500\n녕\n",
                    "duration_seconds": 2.5,
                    "sample_rate_hz": 24000,
                    "synthesis_mode": "voice_design",
                    "subtitle_count": 5,
                    "timestamps": [
                        {"char": "안", "start_time": 0.1, "end_time": 0.3},
                        {"char": "녕", "start_time": 0.3, "end_time": 0.5},
                    ],
                    "synthesis_time_ms": 520.3,
                    "request_id": "x1y2z3a4b5c6",
                }
            ]
        },
    )

    status: str = Field(..., description="Response status")
    audio_path: str = Field(..., description="Path to generated audio file")
    srt_path: str = Field(..., description="Path to generated SRT file")
    srt_content: str = Field(..., description="SRT subtitle content (one char = one subtitle)")
    duration_seconds: float = Field(..., description="Audio duration in seconds")
    sample_rate_hz: int = Field(..., description="Audio sample rate")
    synthesis_mode: str = Field(
        ..., description="Synthesis mode used: voice_design | custom_voice | voice_clone"
    )
    subtitle_count: int = Field(..., description="Number of subtitle entries (= character count)")
    timestamps: List[CharTimestamp] = Field(..., description="Character-level timestamps")
    synthesis_time_ms: float = Field(..., description="Total synthesis time in milliseconds")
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

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "error",
                    "error_code": "INVALID_TEXT",
                    "message": "Text must be between 1 and 1000 characters",
                    "details": None,
                    "request_id": "err123abc456",
                }
            ]
        },
    )

    status: str = Field(default="error", description="Response status")
    error_code: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Error details")
    request_id: str = Field(..., description="Unique request ID")
