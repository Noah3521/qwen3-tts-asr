"""Pytest configuration and fixtures."""
import pytest
import numpy as np
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from src.main import app
from src.config import settings
from src.api.routes.synthesis import get_model_manager


def _make_mock_model_manager():
    """Create a mock ModelManager that returns instant mock audio."""
    mock_mgr = MagicMock()
    mock_mgr.load_model.return_value = {"id": "mock", "mock": True}
    mock_mgr.synthesize.side_effect = lambda **kw: (
        np.sin(np.linspace(0, 1, 24000, dtype=np.float32)) * 0.3
    )
    return mock_mgr


@pytest.fixture
def client():
    """FastAPI test client with mocked ModelManager."""
    mock_mgr = _make_mock_model_manager()
    app.dependency_overrides[get_model_manager] = lambda: mock_mgr
    yield TestClient(app)
    app.dependency_overrides.pop(get_model_manager, None)


@pytest.fixture
def settings_fixture():
    """Settings fixture."""
    return settings


@pytest.fixture
def sample_text():
    """Sample text for synthesis."""
    return "Hello, this is a test message."


@pytest.fixture
def sample_chinese_text():
    """Sample Chinese text."""
    return "你好，欢迎使用我们的语音服务。"


@pytest.fixture
def sample_voice_description():
    """Sample voice description."""
    return "A warm, friendly female voice with a British accent, speaking at normal speed with clear pronunciation"


@pytest.fixture
def valid_speaker_id():
    """Valid speaker ID."""
    return "speaker_001"


@pytest.fixture
def valid_language():
    """Valid language code."""
    return "en"


@pytest.fixture
def valid_languages():
    """All valid language codes."""
    return ["zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"]


@pytest.fixture
def valid_emotions():
    """All valid emotions."""
    return ["neutral", "happy", "sad", "angry", "calm", "excited"]


@pytest.fixture
def valid_model_ids():
    """All valid model IDs."""
    return ["voice_design", "custom_voice_large", "custom_voice_small", "voice_clone_large", "voice_clone_small"]
