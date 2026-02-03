"""Unit tests for language code validation."""
import pytest
from src.core.validation import validate_language, normalize_language
from src.config import settings


class TestLanguageValidation:
    """Language code validation tests."""

    def test_valid_language_english(self):
        """Test valid English language code."""
        is_valid, error = validate_language("en")
        assert is_valid is True
        assert error is None

    def test_valid_language_chinese(self):
        """Test valid Chinese language code."""
        is_valid, error = validate_language("zh")
        assert is_valid is True
        assert error is None

    def test_all_supported_languages(self, valid_languages):
        """Test all supported languages."""
        for lang in valid_languages:
            is_valid, error = validate_language(lang)
            assert is_valid is True, f"Language {lang} should be valid"
            assert error is None

    def test_case_insensitive_validation(self):
        """Test case-insensitive language code validation."""
        is_valid, error = validate_language("EN")
        assert is_valid is True
        assert error is None

    def test_language_with_spaces(self):
        """Test language code with leading/trailing spaces."""
        is_valid, error = validate_language(" en ")
        assert is_valid is True
        assert error is None

    def test_invalid_language_code(self):
        """Test invalid language code."""
        is_valid, error = validate_language("xx")
        assert is_valid is False
        assert "not supported" in error.lower()

    def test_invalid_language_three_letter_code(self):
        """Test invalid three-letter language code."""
        is_valid, error = validate_language("eng")
        assert is_valid is False
        assert "not supported" in error.lower()

    def test_language_with_numbers(self):
        """Test language code with numbers."""
        is_valid, error = validate_language("en1")
        assert is_valid is False
        assert "not supported" in error.lower()

    def test_language_empty_string(self):
        """Test empty language string."""
        is_valid, error = validate_language("")
        assert is_valid is False

    def test_language_none_string(self):
        """Test 'None' string as language."""
        is_valid, error = validate_language("None")
        assert is_valid is False

    def test_normalize_language_lowercase(self):
        """Test language normalization to lowercase."""
        normalized = normalize_language("EN")
        assert normalized == "en"

    def test_normalize_language_with_spaces(self):
        """Test language normalization removes spaces."""
        normalized = normalize_language("  en  ")
        assert normalized == "en"

    def test_normalize_language_already_normalized(self):
        """Test normalizing already normalized language."""
        normalized = normalize_language("en")
        assert normalized == "en"

    def test_normalize_language_mixed_case(self):
        """Test normalizing mixed case language."""
        normalized = normalize_language("En")
        assert normalized == "en"

    def test_language_validation_error_message_contains_supported_list(self):
        """Test that validation error message contains list of supported languages."""
        is_valid, error = validate_language("invalid")
        assert is_valid is False
        # Should mention supported languages
        assert "supported" in error.lower()

    def test_all_config_languages_validate(self):
        """Test all languages in config are valid."""
        for lang in settings.SUPPORTED_LANGUAGES:
            is_valid, error = validate_language(lang)
            assert is_valid is True, f"Config language {lang} should be valid"
            assert error is None
