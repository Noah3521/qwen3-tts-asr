"""Audio file management endpoints."""
import uuid
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import FileResponse

from src.config import settings
from src.core.errors import FileNotFoundException, FileWriteException
from src.core.audio import (
    delete_audio_file,
    list_audio_files,
    extract_audio_duration_from_file,
)
from src.api.schemas import (
    AudioListResponse,
    AudioFileInfo,
    DeleteAudioResponse,
)

router = APIRouter(tags=["audio"])


def get_request_id(request: Request) -> str:
    """Get request ID from request state."""
    return getattr(request.state, "request_id", str(uuid.uuid4())[:12])


def extract_audio_id_from_path(path: str) -> str:
    """Extract audio ID from file path."""
    return Path(path).stem


@router.get("/audio/list", response_model=AudioListResponse, summary="생성된 오디오 파일 목록 조회")
async def list_audio_files_endpoint(request: Request) -> AudioListResponse:
    """
    List all generated audio files.

    Args:
        request: FastAPI request

    Returns:
        AudioListResponse with list of files and total size
    """
    files_info = list_audio_files()

    # Calculate total size in MB
    total_size_mb = sum(f["size_bytes"] for f in files_info) / (1024 * 1024)

    # Convert to AudioFileInfo objects
    audio_files = []
    for f in files_info:
        audio_files.append(
            AudioFileInfo(
                audio_id=extract_audio_id_from_path(f["path"]),
                filename=f["filename"],
                path=f["path"],
                size_bytes=f["size_bytes"],
                duration_seconds=f["duration_seconds"],
                created_at=datetime.fromisoformat(f["created_at"]),
                synthesis_type=extract_synthesis_type_from_filename(f["filename"]),
                speaker_id=None,  # Not tracked yet
                clone_id=None,  # Not tracked yet
            )
        )

    return AudioListResponse(
        total_files=len(audio_files),
        total_size_mb=total_size_mb,
        files=audio_files,
    )


@router.get("/audio/{audio_id}", summary="오디오 파일 다운로드")
async def get_audio_file(audio_id: str, request: Request) -> FileResponse:
    """
    Download generated audio file.

    Args:
        audio_id: Audio file ID (filename stem)
        request: FastAPI request

    Returns:
        FileResponse with WAV file

    Raises:
        FileNotFoundException: If file doesn't exist
    """
    output_dir = settings.get_output_dir()

    # Search for file with matching ID
    for wav_file in output_dir.glob(f"{audio_id}*.wav"):
        return FileResponse(
            path=wav_file,
            filename=wav_file.name,
            media_type="audio/wav",
        )

    raise FileNotFoundException(audio_id)


@router.delete("/audio/{audio_id}", response_model=DeleteAudioResponse, summary="오디오 파일 삭제")
async def delete_audio_file_endpoint(audio_id: str, request: Request) -> DeleteAudioResponse:
    """
    Delete generated audio file.

    Args:
        audio_id: Audio file ID (filename stem)
        request: FastAPI request

    Returns:
        DeleteAudioResponse with confirmation

    Raises:
        FileNotFoundException: If file doesn't exist
    """
    output_dir = settings.get_output_dir()
    request_id = get_request_id(request)

    # Search for file with matching ID
    for wav_file in output_dir.glob(f"{audio_id}*.wav"):
        if delete_audio_file(str(wav_file)):
            return DeleteAudioResponse(
                status="success",
                message=f"Audio file '{audio_id}' deleted successfully",
            )
        else:
            raise FileWriteException(f"Failed to delete audio file '{audio_id}'")

    raise FileNotFoundException(audio_id)


def extract_synthesis_type_from_filename(filename: str) -> str:
    """
    Extract synthesis type from filename.

    Args:
        filename: Filename from save_audio_file

    Returns:
        Synthesis type (voice_design, custom_voice, voice_clone, etc.)
    """
    # Filename format: {type}_{timestamp}_{id}.wav
    parts = filename.split("_")
    if len(parts) >= 3:
        return parts[0]
    return "unknown"
