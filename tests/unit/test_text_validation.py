"""Unit tests for text validation."""
import pytest
from src.core.validation import validate_text
from src.config import settings


class TestTextValidation:
    """Text validation tests."""

    def test_valid_text(self):
        """Test valid text input."""
        is_valid, error = validate_text("Hello, world!")
        assert is_valid is True
        assert error is None

    def test_empty_text(self):
        """Test empty text input."""
        is_valid, error = validate_text("")
        assert is_valid is False
        assert "empty" in error.lower()

    def test_text_exceeds_max_length(self):
        """Test text exceeding maximum length."""
        long_text = "a" * (settings.TEXT_MAX_LENGTH + 1)
        is_valid, error = validate_text(long_text)
        assert is_valid is False
        assert "exceeds" in error.lower()
        assert str(settings.TEXT_MAX_LENGTH) in error

    def test_text_at_max_length(self):
        """Test text at exactly maximum length."""
        text = "a" * settings.TEXT_MAX_LENGTH
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_text_with_special_characters(self):
        """Test text with special characters."""
        text = "Hello! @#$%^&*() 你好 مرحبا"
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_text_with_newlines(self):
        """Test text with newlines and tabs."""
        text = "Line 1\nLine 2\nLine 3\tTabbed"
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_text_with_numbers_and_punctuation(self):
        """Test text with numbers and punctuation."""
        text = "The year is 2024. Cost: $99.99. Contact: +1-234-567-8900"
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_single_character_text(self):
        """Test single character text."""
        is_valid, error = validate_text("a")
        assert is_valid is True
        assert error is None

    def test_unicode_text(self):
        """Test Unicode text."""
        text = "こんにちは世界"  # Japanese
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_arabic_text(self):
        """Test Arabic text."""
        text = "مرحبا بالعالم"  # Arabic hello world
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_mixed_language_text(self):
        """Test mixed language text."""
        text = "Hello 你好 こんにちは"
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_text_with_repeated_characters(self):
        """Test text with repeated characters."""
        text = "Helloooooooo world!!!!!!!"
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_text_with_only_spaces(self):
        """Test text with only spaces."""
        text = "     "
        is_valid, error = validate_text(text)
        # Spaces are valid input, just not empty
        assert is_valid is True
        assert error is None

    def test_text_with_html_like_content(self):
        """Test text with HTML-like content."""
        text = "<p>This is a test</p>"
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None

    def test_long_sentence_under_limit(self):
        """Test long sentence under character limit."""
        text = "a" * 999
        is_valid, error = validate_text(text)
        assert is_valid is True
        assert error is None
