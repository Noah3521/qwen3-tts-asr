"""Speaker management endpoints."""
import uuid
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Request, UploadFile, File, Form
import numpy as np

from src.config import settings
from src.core import InvalidVoiceCloneException, InvalidLanguageException
from src.core.validation import validate_language, normalize_language
from src.core.audio import validate_audio_file
from src.api.schemas import (
    SpeakersResponse,
    SpeakerInfo,
    VoiceCloneUploadResponse,
    VoiceCloneCreatePromptRequest,
    VoiceCloneCreatePromptResponse,
)

router = APIRouter(tags=["speakers"])


def get_request_id(request: Request) -> str:
    """Get request ID from request state."""
    return getattr(request.state, "request_id", str(uuid.uuid4())[:12])


@router.get("/speakers", response_model=SpeakersResponse, summary="화자 프리셋 목록 조회")
async def list_speakers(request: Request) -> SpeakersResponse:
    """
    List available speaker presets.

    Args:
        request: FastAPI request

    Returns:
        SpeakersResponse with list of available speakers
    """
    speakers = []

    for speaker_id, speaker_info in settings.AVAILABLE_SPEAKERS.items():
        speakers.append(
            SpeakerInfo(
                speaker_id=speaker_id,
                name=speaker_info.get("name", "Unknown"),
                gender=speaker_info.get("gender", "unknown"),
                age_approximate=speaker_info.get("age_approximate", "unknown"),
                accent=speaker_info.get("accent", "neutral"),
                sample_audio_path=f"/samples/{speaker_id}.wav",  # Placeholder
            )
        )

    return SpeakersResponse(speakers=speakers)


@router.post(
    "/voice_clone/upload_reference",
    response_model=VoiceCloneUploadResponse,
    summary="음성 복제용 참조 오디오 업로드",
)
async def upload_reference_audio(
    file: UploadFile = File(...),
    speaker_name: str = Form(...),
    language: str = Form(...),
    request: Request = None,
) -> VoiceCloneUploadResponse:
    """
    Upload reference audio for voice cloning.

    Args:
        file: Audio file (WAV format, 3-5 seconds recommended)
        speaker_name: Name for the speaker
        language: Language code
        request: FastAPI request

    Returns:
        VoiceCloneUploadResponse with upload details

    Raises:
        InvalidLanguageException: If language is not supported
        InvalidAudioFileException: If audio file is invalid
    """
    request_id = get_request_id(request)

    # Validate language
    language = normalize_language(language)
    is_valid, error = validate_language(language)
    if not is_valid:
        raise InvalidLanguageException(language, error)

    # Save uploaded file
    upload_dir = settings.get_upload_dir()
    upload_id = str(uuid.uuid4())[:8]
    file_path = upload_dir / f"{speaker_name.lower().replace(' ', '_')}_{upload_id}.wav"

    try:
        # Read and validate audio file
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)

        # Validate audio file
        is_valid, error_msg, duration = validate_audio_file(str(file_path))
        if not is_valid:
            file_path.unlink()
            raise InvalidVoiceCloneException(f"Invalid audio: {error_msg}")

        return VoiceCloneUploadResponse(
            status="success",
            upload_id=upload_id,
            file_path=str(file_path),
            duration_seconds=duration,
            message="Reference audio uploaded successfully. Use this file path in /voice_clone/create_prompt",
        )

    except Exception as e:
        if file_path.exists():
            file_path.unlink()
        raise InvalidVoiceCloneException(f"Upload failed: {str(e)}")


@router.post(
    "/voice_clone/create_prompt",
    response_model=VoiceCloneCreatePromptResponse,
    summary="참조 오디오로 음성 복제 프롬프트 생성",
)
async def create_voice_clone_prompt(
    request_body: VoiceCloneCreatePromptRequest,
    request: Request,
) -> VoiceCloneCreatePromptResponse:
    """
    Create a voice clone from reference audio.

    Args:
        request_body: Request with reference audio path and speaker name
        request: FastAPI request

    Returns:
        VoiceCloneCreatePromptResponse with voice clone ID

    Raises:
        InvalidLanguageException: If language is not supported
        InvalidAudioFileException: If audio file is invalid or not found
    """
    request_id = get_request_id(request)

    # Validate language
    language = normalize_language(request_body.language)
    is_valid, error = validate_language(language)
    if not is_valid:
        raise InvalidLanguageException(language, error)

    # Validate audio file exists and is valid
    audio_path = Path(request_body.reference_audio_path)
    if not audio_path.exists():
        raise InvalidVoiceCloneException(f"Audio file not found: {request_body.reference_audio_path}")

    is_valid, error_msg, duration = validate_audio_file(str(audio_path))
    if not is_valid:
        raise InvalidVoiceCloneException(f"Invalid audio file: {error_msg}")

    # Check maximum duration (3-5 seconds optimal, but allow up to 10)
    if duration > 10:
        raise InvalidVoiceCloneException(
            f"Reference audio too long ({duration:.1f}s). Maximum 10 seconds allowed."
        )

    # Check minimum duration (at least 1 second)
    if duration < 1:
        raise InvalidVoiceCloneException(
            f"Reference audio too short ({duration:.1f}s). Minimum 1 second required."
        )

    # Create voice clone ID
    clone_id = f"clone_{str(uuid.uuid4())[:8]}"

    # For MVP, we don't actually extract embeddings yet
    # In production, this would extract speaker embeddings and store them

    return VoiceCloneCreatePromptResponse(
        status="success",
        voice_clone_id=clone_id,
        speaker_name=request_body.speaker_name,
        reference_duration_seconds=duration,
        created_at=datetime.utcnow(),
        message=f"Voice clone '{request_body.speaker_name}' created successfully. Use voice_clone_id '{clone_id}' for synthesis requests.",
    )
