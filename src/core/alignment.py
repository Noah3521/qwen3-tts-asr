"""Character-level alignment using Qwen3-ForcedAligner."""
import logging
import re
import unicodedata
from pathlib import Path
from typing import Any, List

logger = logging.getLogger(__name__)

CJK_LANGUAGES = frozenset({"zh", "ko", "ja"})

# Unicode ranges for CJK characters
_CJK_RANGES = (
    (0x4E00, 0x9FFF),    # CJK Unified Ideographs
    (0x3400, 0x4DBF),    # CJK Extension A
    (0xAC00, 0xD7AF),    # Hangul Syllables
    (0x3040, 0x309F),    # Hiragana
    (0x30A0, 0x30FF),    # Katakana
    (0x31F0, 0x31FF),    # Katakana Phonetic Extensions
    (0xFF66, 0xFF9F),    # Half-width Katakana
)


def _is_cjk_char(ch: str) -> bool:
    """Check whether a single character is CJK (Chinese/Japanese/Korean)."""
    cp = ord(ch)
    return any(start <= cp <= end for start, end in _CJK_RANGES)


def extract_characters(text: str, language: str) -> List[str]:
    """Split text into alignment units.

    For CJK languages (zh, ko, ja): each letter-category character becomes
    one unit.  For other languages (en, de, fr, ...): split on whitespace,
    but any embedded CJK character is split individually.

    Args:
        text: Input text string.
        language: ISO-639-1 language code (e.g. "ko", "en").

    Returns:
        Ordered list of character/word units.
    """
    if not text or not text.strip():
        return []

    if language in CJK_LANGUAGES:
        return [
            ch for ch in text
            if unicodedata.category(ch).startswith("L")
        ]

    # Non-CJK: whitespace split, but isolate CJK chars
    units: List[str] = []
    for token in text.split():
        if any(_is_cjk_char(c) for c in token):
            buf: List[str] = []
            for ch in token:
                if _is_cjk_char(ch):
                    if buf:
                        units.append("".join(buf))
                        buf = []
                    units.append(ch)
                else:
                    buf.append(ch)
            if buf:
                units.append("".join(buf))
        else:
            units.append(token)
    return units


def _build_aligner_input(units: List[str]) -> str:
    """Build the ``<timestamp>unit<timestamp>`` formatted input for the aligner."""
    parts = ["<timestamp>"]
    for unit in units:
        parts.append(unit)
        parts.append("<timestamp>")
    return "".join(parts)


_TS_PATTERN = re.compile(r"<(\d+(?:\.\d+)?)>")


def _parse_timestamps(raw_output: str, units: List[str]) -> List[dict]:
    """Parse aligner raw output into a list of timestamp dicts.

    The aligner emits a sequence of ``<float>`` tokens interleaved with text.
    We expect N+1 timestamps for N units: each unit is bounded by a start and
    end timestamp.

    Returns:
        List of ``{"char": str, "start_time": float, "end_time": float}``.
    """
    timestamps = [float(m) for m in _TS_PATTERN.findall(raw_output)]

    if len(timestamps) < 2:
        logger.warning("Not enough timestamps in aligner output")
        return []

    results: List[dict] = []
    for idx, unit in enumerate(units):
        if idx + 1 >= len(timestamps):
            break
        results.append({
            "char": unit,
            "start_time": round(timestamps[idx], 3),
            "end_time": round(timestamps[idx + 1], 3),
        })
    return results


def _split_word_to_chars(
    word_timestamps: List[dict],
    language: str,
) -> List[dict]:
    """Split word-level timestamps into character-level timestamps.

    For CJK languages, each word is split into its constituent characters
    with time distributed proportionally. Non-CJK words are kept as-is.

    Args:
        word_timestamps: Word-level timestamp dicts from the aligner.
        language: ISO-639-1 language code.

    Returns:
        Character-level timestamp dicts.
    """
    if not word_timestamps:
        return []

    char_results: List[dict] = []
    for item in word_timestamps:
        word = item["char"]
        start = item["start_time"]
        end = item["end_time"]

        # Extract letter characters for CJK languages
        if language in CJK_LANGUAGES:
            chars = [
                ch for ch in word
                if unicodedata.category(ch).startswith("L")
            ]
        else:
            chars = [word]

        if len(chars) <= 1:
            char_results.append(item)
            continue

        # Distribute time proportionally across characters
        duration = end - start
        char_duration = duration / len(chars)
        for i, ch in enumerate(chars):
            char_results.append({
                "char": ch,
                "start_time": round(start + char_duration * i, 3),
                "end_time": round(start + char_duration * (i + 1), 3),
            })

    return char_results


def generate_timestamps(
    aligner: Any,
    audio_path: str,
    text: str,
    language: str,
) -> List[dict]:
    """Run forced alignment and return character-level timestamps.

    Args:
        aligner: A loaded ``Qwen3ForcedAligner`` instance.
        audio_path: Path to the WAV audio file.
        text: The original synthesis text.
        language: ISO-639-1 language code.

    Returns:
        List of dicts with keys ``char``, ``start_time``, ``end_time``.
        Returns an empty list when alignment produces no usable output.
    """
    audio_file = Path(audio_path)
    if not audio_file.is_file():
        logger.warning("Audio file not found for alignment: %s", audio_path)
        return []

    units = extract_characters(text, language)
    if not units:
        return []

    # Map ISO-639-1 codes to full language names for the aligner
    _LANG_NAMES = {
        "zh": "Chinese", "en": "English", "ja": "Japanese", "ko": "Korean",
        "de": "German", "fr": "French", "ru": "Russian", "pt": "Portuguese",
        "es": "Spanish", "it": "Italian",
    }
    lang_name = _LANG_NAMES.get(language, language)

    try:
        raw_output = aligner.align(
            audio=audio_path,
            text=text,
            language=lang_name,
        )
    except TypeError:
        # Fallback for aligner versions without language parameter or
        # mock aligners using the old (audio, text) signature
        aligner_text = _build_aligner_input(units)
        try:
            raw_output = aligner.align(
                audio=audio_path,
                text=aligner_text,
            )
        except Exception as e:
            logger.error("Aligner inference failed: %s", e)
            raise
    except Exception as e:
        logger.error("Aligner inference failed: %s", e)
        raise

    # Handle structured output (ForcedAlignResult with .items)
    if isinstance(raw_output, list) and raw_output and hasattr(raw_output[0], "items"):
        word_results: List[dict] = []
        for item in raw_output[0]:
            word_results.append({
                "char": item.text,
                "start_time": round(float(item.start_time), 3),
                "end_time": round(float(item.end_time), 3),
            })
        return _split_word_to_chars(word_results, language)

    # Fallback: parse text-based output (for mock aligners)
    if hasattr(raw_output, "text"):
        raw_text = raw_output.text
    elif isinstance(raw_output, str):
        raw_text = raw_output
    elif isinstance(raw_output, dict):
        raw_text = raw_output.get("text", str(raw_output))
    else:
        raw_text = str(raw_output)

    results = _parse_timestamps(raw_text, units)
    results = _split_word_to_chars(results, language)

    # Apply fix_timestamp if available on the aligner
    if results and hasattr(aligner, "fix_timestamp"):
        try:
            results = aligner.fix_timestamp(results)
        except Exception as e:
            logger.warning("fix_timestamp failed, using raw timestamps: %s", e)

    return results
