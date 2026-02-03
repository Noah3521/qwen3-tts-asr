"""Audio processing utilities."""
import os
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional
import numpy as np
from src.config import settings
from src.core.errors import FileWriteException


def generate_audio_filename(synthesis_type: str) -> str:
    """
    Generate a unique audio filename.

    Args:
        synthesis_type: Type of synthesis (voice_design, custom_voice, voice_clone)

    Returns:
        Filename in format: {type}_{timestamp}_{random_id}.wav
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    random_id = str(uuid.uuid4())[:8]
    return f"{synthesis_type}_{timestamp}_{random_id}.wav"


def save_audio_file(
    audio_data: np.ndarray,
    sample_rate: int = settings.AUDIO_SAMPLE_RATE_HZ,
    synthesis_type: str = "audio",
) -> str:
    """
    Save audio data to WAV file.

    Args:
        audio_data: Audio samples as numpy array
        sample_rate: Sample rate in Hz (default: 24000)
        synthesis_type: Type of synthesis for filename

    Returns:
        Path to saved audio file

    Raises:
        FileWriteException: If file write fails
    """
    try:
        import soundfile as sf
    except ImportError:
        raise FileWriteException("soundfile library not installed")

    try:
        output_dir = settings.get_output_dir()
        filename = generate_audio_filename(synthesis_type)
        filepath = output_dir / filename

        # Ensure audio is in correct format
        if isinstance(audio_data, np.ndarray):
            audio = audio_data
        else:
            audio = np.array(audio_data)

        # Write WAV file
        sf.write(str(filepath), audio, sample_rate, subtype="PCM_16")

        return str(filepath)

    except OSError as e:
        if e.errno == 28:  # No space left on device
            raise FileWriteException("Disk space exhausted")
        raise FileWriteException(f"Failed to write audio file: {str(e)}")
    except Exception as e:
        raise FileWriteException(f"Failed to write audio file: {str(e)}")


def delete_audio_file(filepath: str) -> bool:
    """
    Delete an audio file.

    Args:
        filepath: Path to audio file

    Returns:
        True if successful, False otherwise
    """
    try:
        path = Path(filepath)
        if path.exists():
            path.unlink()
            return True
        return False
    except Exception:
        return False


def get_audio_duration(audio_data: np.ndarray, sample_rate: int = settings.AUDIO_SAMPLE_RATE_HZ) -> float:
    """
    Calculate audio duration in seconds.

    Args:
        audio_data: Audio samples as numpy array
        sample_rate: Sample rate in Hz

    Returns:
        Duration in seconds
    """
    if len(audio_data) == 0:
        return 0.0

    return len(audio_data) / sample_rate


def validate_audio_file(filepath: str, max_duration: Optional[float] = None) -> tuple:
    """
    Validate audio file.

    Args:
        filepath: Path to audio file
        max_duration: Maximum allowed duration in seconds (optional)

    Returns:
        Tuple of (is_valid, error_message, duration)
    """
    try:
        import soundfile as sf
    except ImportError:
        return False, "soundfile library not installed", 0

    try:
        path = Path(filepath)

        if not path.exists():
            return False, "Audio file not found", 0

        if not path.is_file():
            return False, "Path is not a file", 0

        # Read file info without loading all data
        data, sample_rate = sf.read(str(filepath))

        if len(data) == 0:
            return False, "Audio file is empty", 0

        duration = get_audio_duration(data, sample_rate)

        if max_duration and duration > max_duration:
            return (
                False,
                f"Audio duration {duration:.1f}s exceeds maximum {max_duration}s",
                duration,
            )

        return True, None, duration

    except Exception as e:
        return False, f"Failed to validate audio file: {str(e)}", 0


def extract_audio_duration_from_file(filepath: str) -> Optional[float]:
    """
    Extract duration from audio file.

    Args:
        filepath: Path to audio file

    Returns:
        Duration in seconds, or None if file invalid
    """
    try:
        import soundfile as sf

        data, sample_rate = sf.read(filepath)
        return get_audio_duration(data, sample_rate)
    except Exception:
        return None


def list_audio_files() -> list:
    """
    List all audio files in output directory.

    Returns:
        List of dicts with file info
    """
    output_dir = settings.get_output_dir()
    files = []

    try:
        for wav_file in output_dir.glob("*.wav"):
            try:
                stat = wav_file.stat()
                duration = extract_audio_duration_from_file(str(wav_file))

                files.append(
                    {
                        "filename": wav_file.name,
                        "path": str(wav_file),
                        "size_bytes": stat.st_size,
                        "duration_seconds": duration or 0,
                        "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    }
                )
            except Exception:
                continue

        # Sort by creation time, newest first
        files.sort(key=lambda x: x["created_at"], reverse=True)
        return files

    except Exception:
        return []


def cleanup_old_audio_files(days: int = settings.AUDIO_CLEANUP_DAYS) -> int:
    """
    Delete audio files older than specified days.

    Args:
        days: Number of days to retain

    Returns:
        Number of files deleted
    """
    import time

    output_dir = settings.get_output_dir()
    cutoff_time = time.time() - (days * 24 * 3600)
    deleted_count = 0

    try:
        for wav_file in output_dir.glob("*.wav"):
            try:
                stat = wav_file.stat()
                if stat.st_ctime < cutoff_time:
                    wav_file.unlink()
                    deleted_count += 1
            except Exception:
                continue

    except Exception:
        pass

    return deleted_count
