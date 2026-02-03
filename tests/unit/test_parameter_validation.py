"""Unit tests for parameter validation."""
import pytest
from src.core.validation import (
    validate_speed,
    validate_temperature,
    validate_speaker_id,
    validate_emotion,
    validate_model_id,
)
from src.config import settings


class TestSpeedValidation:
    """Speed parameter validation tests."""

    def test_valid_speed_default(self):
        """Test valid default speed."""
        is_valid, error = validate_speed(1.0)
        assert is_valid is True
        assert error is None

    def test_valid_speed_minimum(self):
        """Test valid minimum speed."""
        is_valid, error = validate_speed(settings.SPEED_MIN)
        assert is_valid is True
        assert error is None

    def test_valid_speed_maximum(self):
        """Test valid maximum speed."""
        is_valid, error = validate_speed(settings.SPEED_MAX)
        assert is_valid is True
        assert error is None

    def test_valid_speed_midrange(self):
        """Test various valid speeds."""
        for speed in [0.5, 0.75, 1.0, 1.5, 2.0]:
            is_valid, error = validate_speed(speed)
            assert is_valid is True, f"Speed {speed} should be valid"
            assert error is None

    def test_speed_below_minimum(self):
        """Test speed below minimum."""
        is_valid, error = validate_speed(0.4)
        assert is_valid is False
        assert "between" in error.lower()

    def test_speed_above_maximum(self):
        """Test speed above maximum."""
        is_valid, error = validate_speed(2.5)
        assert is_valid is False
        assert "between" in error.lower()

    def test_speed_invalid_type_string(self):
        """Test speed with string value."""
        is_valid, error = validate_speed("fast")
        assert is_valid is False
        assert "number" in error.lower()

    def test_speed_negative(self):
        """Test negative speed."""
        is_valid, error = validate_speed(-1.0)
        assert is_valid is False


class TestTemperatureValidation:
    """Temperature parameter validation tests."""

    def test_valid_temperature_default(self):
        """Test valid default temperature."""
        is_valid, error = validate_temperature(0.7)
        assert is_valid is True
        assert error is None

    def test_valid_temperature_minimum(self):
        """Test valid minimum temperature."""
        is_valid, error = validate_temperature(settings.TEMPERATURE_MIN)
        assert is_valid is True
        assert error is None

    def test_valid_temperature_maximum(self):
        """Test valid maximum temperature."""
        is_valid, error = validate_temperature(settings.TEMPERATURE_MAX)
        assert is_valid is True
        assert error is None

    def test_valid_temperature_various(self):
        """Test various valid temperatures."""
        for temp in [0.1, 0.3, 0.5, 0.7, 0.9, 1.0]:
            is_valid, error = validate_temperature(temp)
            assert is_valid is True, f"Temperature {temp} should be valid"
            assert error is None

    def test_temperature_below_minimum(self):
        """Test temperature below minimum."""
        is_valid, error = validate_temperature(0.05)
        assert is_valid is False

    def test_temperature_above_maximum(self):
        """Test temperature above maximum."""
        is_valid, error = validate_temperature(1.5)
        assert is_valid is False

    def test_temperature_invalid_type(self):
        """Test temperature with invalid type."""
        is_valid, error = validate_temperature("warm")
        assert is_valid is False


class TestSpeakerValidation:
    """Speaker ID validation tests."""

    def test_valid_speaker_ids(self):
        """Test all valid speaker IDs."""
        for speaker_id in settings.AVAILABLE_SPEAKERS.keys():
            is_valid, error = validate_speaker_id(speaker_id)
            assert is_valid is True, f"Speaker {speaker_id} should be valid"
            assert error is None

    def test_speaker_001_valid(self, valid_speaker_id):
        """Test speaker_001 is valid."""
        is_valid, error = validate_speaker_id(valid_speaker_id)
        assert is_valid is True
        assert error is None

    def test_invalid_speaker_id(self):
        """Test invalid speaker ID."""
        is_valid, error = validate_speaker_id("speaker_999")
        assert is_valid is False
        assert "not found" in error.lower()

    def test_speaker_case_sensitive(self):
        """Test that speaker IDs are case-sensitive."""
        is_valid, error = validate_speaker_id("SPEAKER_001")
        assert is_valid is False

    def test_speaker_empty_string(self):
        """Test empty speaker ID."""
        is_valid, error = validate_speaker_id("")
        assert is_valid is False


class TestEmotionValidation:
    """Emotion parameter validation tests."""

    def test_valid_emotions(self, valid_emotions):
        """Test all valid emotions."""
        for emotion in valid_emotions:
            is_valid, error = validate_emotion(emotion)
            assert is_valid is True, f"Emotion {emotion} should be valid"
            assert error is None

    def test_emotion_neutral(self):
        """Test neutral emotion."""
        is_valid, error = validate_emotion("neutral")
        assert is_valid is True
        assert error is None

    def test_emotion_case_insensitive(self):
        """Test emotion case-insensitivity."""
        is_valid, error = validate_emotion("HAPPY")
        assert is_valid is True
        assert error is None

    def test_invalid_emotion(self):
        """Test invalid emotion."""
        is_valid, error = validate_emotion("angry_loud")
        assert is_valid is False
        assert "not supported" in error.lower()

    def test_emotion_with_spaces(self):
        """Test emotion with spaces."""
        is_valid, error = validate_emotion("  happy  ")
        assert is_valid is True  # Should strip and validate


class TestModelIdValidation:
    """Model ID validation tests."""

    def test_valid_model_ids(self, valid_model_ids):
        """Test all valid model IDs."""
        for model_id in valid_model_ids:
            is_valid, error = validate_model_id(model_id)
            assert is_valid is True, f"Model {model_id} should be valid"
            assert error is None

    def test_voice_design_model_valid(self):
        """Test voice_design model is valid."""
        is_valid, error = validate_model_id("voice_design")
        assert is_valid is True
        assert error is None

    def test_custom_voice_large_valid(self):
        """Test custom_voice_large model is valid."""
        is_valid, error = validate_model_id("custom_voice_large")
        assert is_valid is True
        assert error is None

    def test_invalid_model_id(self):
        """Test invalid model ID."""
        is_valid, error = validate_model_id("nonexistent_model")
        assert is_valid is False
        assert "not found" in error.lower()

    def test_model_id_case_sensitive(self):
        """Test model IDs are case-sensitive."""
        is_valid, error = validate_model_id("VOICE_DESIGN")
        assert is_valid is False
