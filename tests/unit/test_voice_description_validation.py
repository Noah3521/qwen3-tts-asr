"""Unit tests for voice description validation."""
import pytest
from src.core.validation import validate_voice_description, get_voice_description_warnings
from src.config import settings


class TestVoiceDescriptionValidation:
    """Voice description validation tests."""

    def test_valid_voice_description(self, sample_voice_description):
        """Test valid voice description."""
        is_valid, error = validate_voice_description(sample_voice_description)
        assert is_valid is True
        assert error is None

    def test_voice_description_too_short(self):
        """Test voice description below minimum length."""
        short_desc = "Nice voice"
        is_valid, error = validate_voice_description(short_desc)
        assert is_valid is False
        assert "too short" in error.lower()
        assert str(settings.VOICE_DESCRIPTION_MIN_LENGTH) in error

    def test_voice_description_too_long(self):
        """Test voice description exceeding maximum length."""
        long_desc = "a" * (settings.VOICE_DESCRIPTION_MAX_LENGTH + 1)
        is_valid, error = validate_voice_description(long_desc)
        assert is_valid is False
        assert "exceeds" in error.lower()
        assert str(settings.VOICE_DESCRIPTION_MAX_LENGTH) in error

    def test_voice_description_at_min_length(self):
        """Test voice description at minimum length."""
        min_desc = "a" * settings.VOICE_DESCRIPTION_MIN_LENGTH
        is_valid, error = validate_voice_description(min_desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_at_max_length(self):
        """Test voice description at maximum length."""
        max_desc = "a" * settings.VOICE_DESCRIPTION_MAX_LENGTH
        is_valid, error = validate_voice_description(max_desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_with_required_attributes(self):
        """Test voice description with all required attributes."""
        desc = "Young adult female, British accent, enthusiastic, professional tone, speaks clearly"
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_with_gender(self):
        """Test voice description specifying gender."""
        desc = "Male voice with a deep tone and clear pronunciation"
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_with_accent(self):
        """Test voice description specifying accent."""
        desc = "American accent with friendly and warm tone, good for customer service"
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_with_emotions(self):
        """Test voice description with emotions."""
        desc = "Happy, excited female voice speaking at a normal pace with enthusiasm"
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_with_special_characters(self):
        """Test voice description with special characters."""
        desc = "A warm, friendly female voice! (professional) speaking @ normal pace with 'clear' pronunciation."
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_unicode(self):
        """Test voice description with Unicode."""
        desc = "一个温暖、友好的女性声音，带有美国口音，说话清晰"  # Chinese description
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_multilingual(self):
        """Test voice description with mixed languages."""
        desc = "A female voice speaking English with a subtle French accent, très naturelle"
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_warnings_missing_gender(self):
        """Test warnings for missing gender specification."""
        desc = "A voice that is warm and friendly, speaking at a normal pace with clear pronunciation"
        warnings = get_voice_description_warnings(desc)
        assert any("gender" in w.lower() for w in warnings)

    def test_voice_description_warnings_missing_age(self):
        """Test warnings for missing age specification."""
        desc = "A female voice that is warm and friendly, speaking at a normal pace with clear pronunciation"
        warnings = get_voice_description_warnings(desc)
        assert any("age" in w.lower() for w in warnings)

    def test_voice_description_warnings_missing_emotion(self):
        """Test warnings for missing emotion specification."""
        desc = "A young adult female voice with British accent, speaking at a normal pace"
        warnings = get_voice_description_warnings(desc)
        assert any("emotion" in w.lower() or "emotional" in w.lower() or "tone" in w.lower()
                  for w in warnings)

    def test_voice_description_full_specification(self):
        """Test voice description with full specification."""
        desc = "A young adult female, British accent, enthusiastic and professional tone, speaking clearly at normal pace"
        warnings = get_voice_description_warnings(desc)
        assert len(warnings) == 0 or len(warnings) <= 1  # May have minimal warnings

    def test_voice_description_vague_keywords_generate_warnings(self):
        """Test that vague descriptions generate warnings."""
        desc = "A normal voice speaking normally about normal things in a normal way"
        warnings = get_voice_description_warnings(desc)
        assert len(warnings) > 0

    def test_voice_description_repeated_text_at_boundary(self):
        """Test voice description at exact boundary."""
        desc = "ab" * 10  # 20 characters, minimum required
        is_valid, error = validate_voice_description(desc)
        assert is_valid is True
        assert error is None

    def test_voice_description_one_char_short_of_min(self):
        """Test voice description one character short of minimum."""
        desc = "a" * (settings.VOICE_DESCRIPTION_MIN_LENGTH - 1)
        is_valid, error = validate_voice_description(desc)
        assert is_valid is False
