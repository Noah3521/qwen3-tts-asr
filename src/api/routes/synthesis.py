"""Text-to-speech synthesis endpoints."""
import logging
import time
import uuid
from datetime import datetime
from typing import List, Optional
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
    InvalidVoiceCloneException,
    InvalidRequestException,
    AlignmentException,
    ModelNotFoundException,
)
from src.core.validation import normalize_language, get_voice_description_warnings
from src.core.audio import save_audio_file, generate_audio_filename
from src.core.alignment import generate_timestamps
from src.api.schemas import (
    CharTimestamp,
    VoiceDesignRequest,
    VoiceDesignResponse,
    CustomVoiceRequest,
    CustomVoiceResponse,
    VoiceCloneSynthesisRequest,
    VoiceCloneSynthesisResponse,
    AllInOneRequest,
    AllInOneResponse,
)
from src.core.srt import generate_srt_content, save_srt_file
from src.models.model_manager import ModelManager
from src.models.aligner_manager import AlignerManager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["synthesis"])

model_manager: ModelManager = None
aligner_manager: AlignerManager = None


def get_model_manager() -> ModelManager:
    """Dependency to get model manager."""
    global model_manager
    if model_manager is None:
        model_manager = ModelManager()
    return model_manager


def get_request_id(request: Request) -> str:
    """Get request ID from request state."""
    return getattr(request.state, "request_id", str(uuid.uuid4())[:12])


def _try_generate_timestamps(
    text: str,
    language: str,
    audio_path: str,
    return_timestamps: bool,
) -> Optional[List[CharTimestamp]]:
    """Attempt timestamp generation; return None on failure or when not requested."""
    if not return_timestamps or aligner_manager is None:
        return None

    try:
        aligner_manager.load_aligner()
        raw_timestamps = generate_timestamps(
            aligner=aligner_manager.get_aligner(),
            audio_path=audio_path,
            text=text,
            language=language,
        )
        return [
            CharTimestamp(
                char=ts["char"],
                start_time=ts["start_time"],
                end_time=ts["end_time"],
            )
            for ts in raw_timestamps
        ] or None
    except Exception as e:
        logger.warning("Timestamp generation failed: %s", e)
        return None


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


@router.post(
    "/synthesis/voice_design",
    response_model=VoiceDesignResponse,
    summary="Voice Design 음성 합성",
    description=(
        "자연어 음성 설명(voice_description)을 기반으로 새로운 음성을 생성합니다.\n\n"
        "`return_timestamps=true`를 설정하면 글자/단어 단위 타임스탬프를 함께 반환합니다."
    ),
    responses={
        400: {"description": "잘못된 요청 (텍스트, 언어, 음성 설명 유효성 검증 실패)"},
        404: {"description": "모델을 찾을 수 없음"},
        500: {"description": "서버 내부 오류"},
    },
)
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

    timestamps = _try_generate_timestamps(
        text=request.text,
        language=language,
        audio_path=audio_path,
        return_timestamps=request.return_timestamps,
    )

    return VoiceDesignResponse(
        status="success",
        audio_path=audio_path,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
        timestamps=timestamps,
    )


@router.post(
    "/synthesis/custom_voice",
    response_model=CustomVoiceResponse,
    summary="Custom Voice 음성 합성",
    description=(
        "사전 정의된 화자 프리셋(speaker_id)을 사용하여 음성을 합성합니다.\n\n"
        "사용 가능한 화자 목록은 `GET /speakers` 엔드포인트에서 확인할 수 있습니다."
    ),
    responses={
        400: {"description": "잘못된 요청 (텍스트, 언어, 화자 ID 유효성 검증 실패)"},
        404: {"description": "모델을 찾을 수 없음"},
        500: {"description": "서버 내부 오류"},
    },
)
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

    timestamps = _try_generate_timestamps(
        text=request.text,
        language=language,
        audio_path=audio_path,
        return_timestamps=request.return_timestamps,
    )

    return CustomVoiceResponse(
        status="success",
        audio_path=audio_path,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        speaker_used=request.speaker_id,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
        timestamps=timestamps,
    )


@router.post(
    "/synthesis/voice_clone",
    response_model=VoiceCloneSynthesisResponse,
    summary="Voice Clone 음성 합성",
    description=(
        "복제된 음성(voice_clone_id)을 사용하여 음성을 합성합니다.\n\n"
        "먼저 `POST /voice_clone/upload_reference` 와 "
        "`POST /voice_clone/create_prompt` 로 음성을 복제한 뒤 사용하세요."
    ),
    responses={
        400: {"description": "잘못된 요청 (텍스트, 언어, 클론 ID 유효성 검증 실패)"},
        404: {"description": "모델을 찾을 수 없음"},
        500: {"description": "서버 내부 오류"},
    },
)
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

    timestamps = _try_generate_timestamps(
        text=request.text,
        language=language,
        audio_path=audio_path,
        return_timestamps=request.return_timestamps,
    )

    return VoiceCloneSynthesisResponse(
        status="success",
        audio_path=audio_path,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        voice_clone_id=request.voice_clone_id,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
        timestamps=timestamps,
    )


_DEFAULT_MODEL_FOR_MODE = {
    "voice_design": "voice_design",
    "custom_voice": "custom_voice_large",
    "voice_clone": "voice_clone_large",
}


def _detect_synthesis_mode(request: AllInOneRequest) -> str:
    """Determine synthesis mode from the provided fields.

    Returns:
        One of 'voice_design', 'custom_voice', 'voice_clone'.

    Raises:
        InvalidRequestException: If zero or multiple mode fields are set.
    """
    modes = []
    if request.voice_description is not None:
        modes.append("voice_design")
    if request.speaker_id is not None:
        modes.append("custom_voice")
    if request.voice_clone_id is not None:
        modes.append("voice_clone")

    if len(modes) == 0:
        raise InvalidRequestException(
            "Exactly one of voice_description, speaker_id, or voice_clone_id must be provided"
        )
    if len(modes) > 1:
        raise InvalidRequestException(
            "Only one of voice_description, speaker_id, or voice_clone_id may be provided"
        )
    return modes[0]


def _generate_timestamps_required(
    text: str,
    language: str,
    audio_path: str,
) -> List[CharTimestamp]:
    """Generate timestamps, raising AlignmentException on failure."""
    if aligner_manager is None:
        raise AlignmentException("Aligner is not available")

    try:
        aligner_manager.load_aligner()
        raw_timestamps = generate_timestamps(
            aligner=aligner_manager.get_aligner(),
            audio_path=audio_path,
            text=text,
            language=language,
        )
    except AlignmentException:
        raise
    except Exception as e:
        raise AlignmentException(f"Timestamp generation failed: {e}")

    if not raw_timestamps:
        raise AlignmentException("Alignment produced no timestamps")

    return [
        CharTimestamp(
            char=ts["char"],
            start_time=ts["start_time"],
            end_time=ts["end_time"],
        )
        for ts in raw_timestamps
    ]


@router.post(
    "/synthesis/all_in_one",
    response_model=AllInOneResponse,
    summary="올인원 음성 합성 + SRT 자막",
    description=(
        "음성 합성, 강제 정렬(글자 단위 타임스탬프), SRT 자막 생성을 "
        "단일 호출로 처리합니다.\n\n"
        "`voice_description`, `speaker_id`, `voice_clone_id` 중 "
        "**정확히 하나**를 지정하여 합성 모드를 결정합니다."
    ),
    responses={
        400: {"description": "잘못된 요청 (모드 미지정, 유효하지 않은 파라미터)"},
        500: {"description": "서버 오류 (정렬 실패, 모델 오류)"},
    },
)
async def synthesize_all_in_one(
    request: AllInOneRequest,
    http_request: Request,
    manager: ModelManager = Depends(get_model_manager),
) -> AllInOneResponse:
    """Generate speech, timestamps, and SRT subtitles in a single call.

    Automatically selects synthesis mode based on which field is provided:
    - voice_description -> voice_design
    - speaker_id -> custom_voice
    - voice_clone_id -> voice_clone
    """
    request_id = get_request_id(http_request)
    start_time = time.time()

    # 1. Detect synthesis mode
    synthesis_mode = _detect_synthesis_mode(request)
    model_id = request.model_id or _DEFAULT_MODEL_FOR_MODE[synthesis_mode]

    # 2. Common validations
    is_valid, error = validate_text(request.text)
    if not is_valid:
        raise InvalidTextException(error)

    language = normalize_language(request.language)
    is_valid, error = validate_language(language)
    if not is_valid:
        raise InvalidLanguageException(language, error)

    is_valid, error = validate_speed(request.speed)
    if not is_valid:
        raise InvalidTextException(f"Invalid speed: {error}")

    is_valid, error = validate_temperature(request.temperature)
    if not is_valid:
        raise InvalidTextException(f"Invalid temperature: {error}")

    is_valid, error = validate_model_id(model_id)
    if not is_valid:
        raise ModelNotFoundException(model_id)

    # 3. Mode-specific validation
    if synthesis_mode == "voice_design":
        is_valid, error = validate_voice_description(request.voice_description)
        if not is_valid:
            raise InvalidVoiceDescriptionException(error)

    elif synthesis_mode == "custom_voice":
        if request.speaker_id not in settings.AVAILABLE_SPEAKERS:
            raise InvalidSpeakerException(request.speaker_id)

    elif synthesis_mode == "voice_clone":
        if not request.voice_clone_id.startswith("clone_"):
            raise InvalidVoiceCloneException(request.voice_clone_id)

    # 4. Load model and synthesize
    manager.load_model(model_id)

    synthesize_kwargs = {
        "model_id": model_id,
        "text": request.text,
        "language": language,
        "speed": request.speed,
    }
    if synthesis_mode == "voice_design":
        synthesize_kwargs["voice_description"] = request.voice_description
        synthesize_kwargs["temperature"] = request.temperature
    elif synthesis_mode == "custom_voice":
        synthesize_kwargs["speaker_id"] = request.speaker_id
    # voice_clone uses defaults

    audio_data = manager.synthesize(**synthesize_kwargs)

    # 5. Save audio
    audio_path = save_audio_file(audio_data, settings.AUDIO_SAMPLE_RATE_HZ, "all_in_one")
    duration_seconds = len(audio_data) / settings.AUDIO_SAMPLE_RATE_HZ

    # 6. Generate timestamps (required for this endpoint)
    timestamps = _generate_timestamps_required(
        text=request.text,
        language=language,
        audio_path=audio_path,
    )

    # 7. Generate and save SRT
    raw_timestamps = [
        {"char": ts.char, "start_time": ts.start_time, "end_time": ts.end_time}
        for ts in timestamps
    ]
    srt_content = generate_srt_content(raw_timestamps)
    srt_path = save_srt_file(srt_content, "all_in_one")

    synthesis_time_ms = (time.time() - start_time) * 1000

    return AllInOneResponse(
        status="success",
        audio_path=audio_path,
        srt_path=srt_path,
        srt_content=srt_content,
        duration_seconds=duration_seconds,
        sample_rate_hz=settings.AUDIO_SAMPLE_RATE_HZ,
        synthesis_mode=synthesis_mode,
        subtitle_count=len(timestamps),
        timestamps=timestamps,
        synthesis_time_ms=synthesis_time_ms,
        request_id=request_id,
    )
