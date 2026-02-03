"""Text-to-speech synthesis endpoints."""
import time
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, Request
import numpy as np

from src.config import settings
from src.core import (
    validate_text,
    validate_language,
    validate_voice_description,
    validate_speed,
    validate_temperature,
    validate_model_id,
    InvalidTextException,
    InvalidLanguageException,
    InvalidVoiceDescriptionException,
    InvalidSpeakerException,
    ModelNotFoundException,
)
from src.core.validation import normalize_language, get_voice_description_warnings
from src.core.audio import save_audio_file, generate_audio_filename
from src.api.schemas import (
    VoiceDesignRequest,
    VoiceDesignResponse,
    CustomVoiceRequest,
    CustomVoiceResponse,
    VoiceCloneSynthesisRequest,
    VoiceCloneSynthesisResponse,
)
from src.models.model_manager import ModelManager

router = APIRouter(tags=["synthesis"])

model_manager: ModelManager = None


def get_model_manager() -> ModelManager:
    """Dependency to get model manager."""
    global model_manager
    if model_manager is None:
        model_manager = ModelManager()
    return model_manager


def get_request_id(request: Request) -> str:
    """Get request ID from request state."""
    return getattr(request.state, "request_id", str(uuid.uuid4())[:12])


def generate_mock_audio(duration_seconds: float = 3.0) -> np.ndarray:
    """
    Generate mock audio for MVP testing.

    Args:
        duration_seconds: Duration of audio to generate

    Returns:
        Audio samples as numpy array
    """
    sample_rate = settings.AUDIO_SAMPLE_RATE_HZ
    num_samples = int(duration_seconds * sample_rate)

    # Generate simple sine wave at 440Hz (A4 note)
    t = np.linspace(0, duration_seconds, num_samples)
    frequency = 440
    audio = np.sin(2 * np.pi * frequency * t) * 0.3  # 30% volume

    # Convert to 16-bit PCM
    audio = (audio * 32767).astype(np.int16)
    return audio


@router.post("/synthesis/voice_design", response_model=VoiceDesignResponse)
async def synthesize_voice_design(
    request: VoiceDesignRequest,
    http_request: Request,
    manager: ModelManager = Depends(get_model_manager),
) -> VoiceDesignResponse:
    """
    Generate speech using voice design (natural language descriptions).

    Args:
        request: VoiceDesignRequest with text, language, and voice_description
        http_request: FastAPI request for tracking
        manager: Model manager instance

    Returns:
        VoiceDesignResponse with audio path and metadata

    Raises:
        InvalidTextException: If text is invalid
        InvalidLanguageException: If language is not supported
        InvalidVoiceDescriptionException: If description is invalid
        ModelNotFoundException: If model doesn't exist
    """
    request_id = get_request_id(http_request)
    start_time = time.time()

    # Validate inputs
    is_valid, error = validate_text(request.text)
    if not is_valid:
        raise InvalidTextException(error)

    language = normalize_language(request.language)
    is_valid, error = validate_language(language)
    if not is_valid:
        raise InvalidLanguageException(language, error)

    is_valid, error = validate_voice_description(request.voice_description)
    if not is_valid:
        raise InvalidVoiceDescriptionException(error)

    is_valid, error = validate_speed(request.speed)
    if not is_valid:
        raise InvalidVoiceDescriptionException(f"Invalid speed: {error}")

    is_valid, error = validate_temperature(request.temperature)
    if not is_valid:
        raise InvalidVoiceDescriptionException(f"Invalid temperature: {error}")

    is_valid, error = validate_model_id(request.model_id)
    if not is_valid:
        raise ModelNotFoundException(request.model_id)

    # Check for voice description quality warnings
    warnings = get_voice_description_warnings(request.voice_description)

    # Load model (will use real or mock)
    model = manager.load_model(request.model_id)

    # Generate audio (real or mock synthesis)
    audio_data = manager.synthesize(
        model_id=request.model_id,
        text=request.text,
        language=language,
        voice_description=request.voice_description,
        speed=request.speed,
        temperature=request.temperature,
    )

    # Save audio file
    audio_path = save_audio_file(audio_data, settings.AUDIO_SAMPLE_RATE_HZ, "voice_design")

    # Calculate duration
    duration_seconds = len(audio_data) / settings.AUDIO_SAMPLE_RATE_HZ
    synthesis_time_ms = (time.time() - start_time) * 1000

    return VoiceDesignResponse(
        status="success",
        audio_path=audio_path,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
    )


@router.post("/synthesis/custom_voice", response_model=CustomVoiceResponse)
async def synthesize_custom_voice(
    request: CustomVoiceRequest,
    http_request: Request,
    manager: ModelManager = Depends(get_model_manager),
) -> CustomVoiceResponse:
    """
    Generate speech using a preset speaker voice.

    Args:
        request: CustomVoiceRequest with text, language, and speaker_id
        http_request: FastAPI request for tracking
        manager: Model manager instance

    Returns:
        CustomVoiceResponse with audio path and metadata

    Raises:
        InvalidTextException: If text is invalid
        InvalidLanguageException: If language is not supported
        InvalidSpeakerException: If speaker doesn't exist
        ModelNotFoundException: If model doesn't exist
    """
    request_id = get_request_id(http_request)
    start_time = time.time()

    # Validate inputs
    is_valid, error = validate_text(request.text)
    if not is_valid:
        raise InvalidTextException(error)

    language = normalize_language(request.language)
    is_valid, error = validate_language(language)
    if not is_valid:
        raise InvalidLanguageException(language, error)

    # Validate speaker ID
    if request.speaker_id not in settings.AVAILABLE_SPEAKERS:
        raise InvalidSpeakerException(request.speaker_id)

    is_valid, error = validate_speed(request.speed)
    if not is_valid:
        raise InvalidTextException(f"Invalid speed: {error}")

    is_valid, error = validate_model_id(request.model_id)
    if not is_valid:
        raise ModelNotFoundException(request.model_id)

    # Load model (will use real or mock)
    model = manager.load_model(request.model_id)

    # Generate audio (real or mock synthesis)
    audio_data = manager.synthesize(
        model_id=request.model_id,
        text=request.text,
        language=language,
        speaker_id=request.speaker_id,
        speed=request.speed,
    )

    # Save audio file
    audio_path = save_audio_file(audio_data, settings.AUDIO_SAMPLE_RATE_HZ, "custom_voice")

    # Calculate duration
    duration_seconds = len(audio_data) / settings.AUDIO_SAMPLE_RATE_HZ
    synthesis_time_ms = (time.time() - start_time) * 1000

    return CustomVoiceResponse(
        status="success",
        audio_path=audio_path,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        speaker_used=request.speaker_id,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
    )


@router.post("/synthesis/voice_clone", response_model=VoiceCloneSynthesisResponse)
async def synthesize_voice_clone(
    request: VoiceCloneSynthesisRequest,
    http_request: Request,
    manager: ModelManager = Depends(get_model_manager),
) -> VoiceCloneSynthesisResponse:
    """
    Generate speech using a cloned voice.

    Args:
        request: VoiceCloneSynthesisRequest with text and voice_clone_id
        http_request: FastAPI request for tracking
        manager: Model manager instance

    Returns:
        VoiceCloneSynthesisResponse with audio path and metadata

    Raises:
        InvalidTextException: If text is invalid
        InvalidLanguageException: If language is not supported
        InvalidVoiceCloneException: If voice clone ID doesn't exist
        ModelNotFoundException: If model doesn't exist
    """
    from src.core.errors import InvalidVoiceCloneException

    request_id = get_request_id(http_request)
    start_time = time.time()

    # Validate inputs
    is_valid, error = validate_text(request.text)
    if not is_valid:
        raise InvalidTextException(error)

    language = normalize_language(request.language)
    is_valid, error = validate_language(language)
    if not is_valid:
        raise InvalidLanguageException(language, error)

    # Check if voice clone exists
    # For MVP, we'll just validate that the ID format is valid
    if not request.voice_clone_id.startswith("clone_"):
        raise InvalidVoiceCloneException(request.voice_clone_id)

    is_valid, error = validate_speed(request.speed)
    if not is_valid:
        raise InvalidTextException(f"Invalid speed: {error}")

    is_valid, error = validate_model_id(request.model_id)
    if not is_valid:
        raise ModelNotFoundException(request.model_id)

    # Load model (will use real or mock)
    model = manager.load_model(request.model_id)

    # Generate audio (real or mock synthesis)
    audio_data = manager.synthesize(
        model_id=request.model_id,
        text=request.text,
        language=language,
        speed=request.speed,
    )

    # Save audio file
    audio_path = save_audio_file(audio_data, settings.AUDIO_SAMPLE_RATE_HZ, "voice_clone")

    # Calculate duration
    duration_seconds = len(audio_data) / settings.AUDIO_SAMPLE_RATE_HZ
    synthesis_time_ms = (time.time() - start_time) * 1000

    return VoiceCloneSynthesisResponse(
        status="success",
        audio_path=audio_path,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        voice_clone_id=request.voice_clone_id,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
    )
