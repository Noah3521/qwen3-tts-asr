"""Integration tests for character-level timestamp endpoints."""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


class TestTimestampDefaultOff:
    """Verify timestamps are absent when not requested (backward compat)."""

    def test_voice_design_no_timestamps_by_default(
        self, client: TestClient, sample_text, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": sample_text,
                "language": "en",
                "voice_description": sample_voice_description,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data.get("timestamps") is None

    def test_custom_voice_no_timestamps_by_default(
        self, client: TestClient, sample_text, valid_speaker_id
    ):
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": sample_text,
                "language": "en",
                "speaker_id": valid_speaker_id,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data.get("timestamps") is None

    def test_voice_clone_no_timestamps_by_default(
        self, client: TestClient, sample_text
    ):
        response = client.post(
            "/synthesis/voice_clone",
            json={
                "text": sample_text,
                "language": "en",
                "voice_clone_id": "clone_test123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data.get("timestamps") is None

    def test_return_timestamps_false_explicit(
        self, client: TestClient, sample_text, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": sample_text,
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": False,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data.get("timestamps") is None


def _mock_aligner_output(text_units):
    """Build a fake aligner output string with monotonic timestamps."""
    parts = []
    t = 0.1
    for unit in text_units:
        parts.append(f"<{t:.2f}>")
        parts.append(unit)
        t += 0.12
    parts.append(f"<{t:.2f}>")
    return "".join(parts)


class TestTimestampWithMockedAligner:
    """Test timestamp generation with a mocked aligner."""

    @pytest.fixture(autouse=True)
    def _setup_mock_aligner(self):
        """Patch the aligner_manager in the synthesis module."""
        from src.api.routes import synthesis

        mock_manager = MagicMock()
        mock_manager.load_aligner.return_value = None

        mock_aligner = MagicMock(spec=[])

        def _align(**kwargs):
            text = kwargs.get("text", "")
            return _mock_aligner_output(
                [ch for ch in "Hello" if ch.isalpha()]
                if "Hello" in text
                else ["안", "녕", "하", "세", "요"]
            )

        mock_aligner.align = _align
        mock_manager.get_aligner.return_value = mock_aligner

        original = synthesis.aligner_manager
        synthesis.aligner_manager = mock_manager
        yield
        synthesis.aligner_manager = original

    def test_voice_design_returns_timestamps(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "Hello",
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["timestamps"] is not None
        assert len(data["timestamps"]) > 0

    def test_timestamp_structure(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "Hello",
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        data = response.json()
        for ts in data["timestamps"]:
            assert "char" in ts
            assert "start_time" in ts
            assert "end_time" in ts
            assert isinstance(ts["char"], str)
            assert isinstance(ts["start_time"], (int, float))
            assert isinstance(ts["end_time"], (int, float))

    def test_timestamp_start_before_end(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "Hello",
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        data = response.json()
        for ts in data["timestamps"]:
            assert ts["start_time"] < ts["end_time"]

    def test_timestamp_monotonic_increase(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "Hello",
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        data = response.json()
        timestamps = data["timestamps"]
        for i in range(1, len(timestamps)):
            assert timestamps[i]["start_time"] >= timestamps[i - 1]["start_time"]

    def test_korean_character_level_timestamps(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "안녕하세요",
                "language": "ko",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        data = response.json()
        assert data["timestamps"] is not None
        chars = [ts["char"] for ts in data["timestamps"]]
        assert chars == ["안", "녕", "하", "세", "요"]

    def test_custom_voice_returns_timestamps(
        self, client: TestClient, valid_speaker_id
    ):
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": "Hello",
                "language": "en",
                "speaker_id": valid_speaker_id,
                "return_timestamps": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["timestamps"] is not None

    def test_voice_clone_returns_timestamps(self, client: TestClient):
        response = client.post(
            "/synthesis/voice_clone",
            json={
                "text": "Hello",
                "language": "en",
                "voice_clone_id": "clone_test123",
                "return_timestamps": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["timestamps"] is not None


class TestTimestampGracefulDegradation:
    """Verify that synthesis succeeds even when alignment fails."""

    @pytest.fixture(autouse=True)
    def _setup_failing_aligner(self):
        """Patch aligner_manager to raise on load."""
        from src.api.routes import synthesis

        mock_manager = MagicMock()
        mock_manager.load_aligner.side_effect = RuntimeError("Model load failed")

        original = synthesis.aligner_manager
        synthesis.aligner_manager = mock_manager
        yield
        synthesis.aligner_manager = original

    def test_voice_design_succeeds_when_aligner_fails(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "Hello world test",
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "audio_path" in data
        assert data.get("timestamps") is None

    def test_custom_voice_succeeds_when_aligner_fails(
        self, client: TestClient, valid_speaker_id
    ):
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": "Hello world test",
                "language": "en",
                "speaker_id": valid_speaker_id,
                "return_timestamps": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data.get("timestamps") is None


class TestTimestampAlignerNotAvailable:
    """Verify synthesis works when aligner_manager is None."""

    @pytest.fixture(autouse=True)
    def _setup_no_aligner(self):
        from src.api.routes import synthesis

        original = synthesis.aligner_manager
        synthesis.aligner_manager = None
        yield
        synthesis.aligner_manager = original

    def test_voice_design_works_without_aligner(
        self, client: TestClient, sample_voice_description
    ):
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "Hello world test",
                "language": "en",
                "voice_description": sample_voice_description,
                "return_timestamps": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data.get("timestamps") is None
