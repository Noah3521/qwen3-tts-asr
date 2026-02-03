"""Integration tests for synthesis endpoints."""
import pytest
from fastapi.testclient import TestClient
from pathlib import Path


class TestVoiceDesignSynthesis:
    """Voice design synthesis endpoint tests."""

    def test_voice_design_with_valid_request(self, client: TestClient, sample_text, sample_voice_description):
        """Test POST /synthesis/voice_design with valid request."""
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
        assert "audio_path" in data
        assert "duration_seconds" in data
        assert data["sample_rate_hz"] == 24000
        assert "synthesis_time_ms" in data
        assert "request_id" in data

    def test_voice_design_with_chinese_text(self, client: TestClient, sample_chinese_text, sample_voice_description):
        """Test voice design with Chinese text."""
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": sample_chinese_text,
                "language": "zh",
                "voice_description": sample_voice_description,
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "success"

    def test_voice_design_with_empty_text(self, client: TestClient, sample_voice_description):
        """Test voice design with empty text."""
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": "",
                "language": "en",
                "voice_description": sample_voice_description,
            },
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error_code"] == "INVALID_TEXT"

    def test_voice_design_with_invalid_language(self, client: TestClient, sample_text, sample_voice_description):
        """Test voice design with invalid language."""
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": sample_text,
                "language": "invalid",
                "voice_description": sample_voice_description,
            },
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error_code"] == "INVALID_LANGUAGE"

    def test_voice_design_with_short_description(self, client: TestClient, sample_text):
        """Test voice design with short voice description."""
        response = client.post(
            "/synthesis/voice_design",
            json={
                "text": sample_text,
                "language": "en",
                "voice_description": "short",
            },
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error_code"] == "INVALID_VOICE_DESCRIPTION"

    def test_voice_design_audio_file_created(self, client: TestClient, sample_text, sample_voice_description):
        """Test that voice design creates audio file."""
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
        audio_path = Path(data["audio_path"])

        # Check file exists and has content
        assert audio_path.exists()
        assert audio_path.stat().st_size > 0


class TestCustomVoiceSynthesis:
    """Custom voice synthesis endpoint tests."""

    def test_custom_voice_with_valid_request(self, client: TestClient, sample_text, valid_speaker_id):
        """Test POST /synthesis/custom_voice with valid request."""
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
        assert data["status"] == "success"
        assert "audio_path" in data
        assert "duration_seconds" in data
        assert data["speaker_used"] == valid_speaker_id
        assert "synthesis_time_ms" in data

    def test_custom_voice_with_all_speakers(self, client: TestClient, sample_text):
        """Test custom voice with all available speakers."""
        speaker_ids = [
            "speaker_001", "speaker_002", "speaker_003",
            "speaker_004", "speaker_005", "speaker_006",
            "speaker_007", "speaker_008", "speaker_009",
        ]

        for speaker_id in speaker_ids:
            response = client.post(
                "/synthesis/custom_voice",
                json={
                    "text": sample_text,
                    "language": "en",
                    "speaker_id": speaker_id,
                },
            )
            assert response.status_code == 200
            data = response.json()
            assert data["speaker_used"] == speaker_id

    def test_custom_voice_with_invalid_speaker(self, client: TestClient, sample_text):
        """Test custom voice with invalid speaker ID."""
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": sample_text,
                "language": "en",
                "speaker_id": "speaker_999",
            },
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error_code"] == "INVALID_SPEAKER_ID"

    def test_custom_voice_with_emotion(self, client: TestClient, sample_text, valid_speaker_id):
        """Test custom voice with emotion parameter."""
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": sample_text,
                "language": "en",
                "speaker_id": valid_speaker_id,
                "emotion": "happy",
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "success"

    def test_custom_voice_with_speed(self, client: TestClient, sample_text, valid_speaker_id):
        """Test custom voice with speed parameter."""
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": sample_text,
                "language": "en",
                "speaker_id": valid_speaker_id,
                "speed": 1.5,
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "success"


class TestVoiceCloneSynthesis:
    """Voice clone synthesis endpoint tests."""

    def test_voice_clone_with_valid_id(self, client: TestClient, sample_text):
        """Test POST /synthesis/voice_clone with valid voice clone ID."""
        response = client.post(
            "/synthesis/voice_clone",
            json={
                "text": sample_text,
                "language": "en",
                "voice_clone_id": "clone_abc12345",
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "success"
        assert "audio_path" in data
        assert data["voice_clone_id"] == "clone_abc12345"

    def test_voice_clone_with_invalid_id_format(self, client: TestClient, sample_text):
        """Test voice clone with invalid ID format."""
        response = client.post(
            "/synthesis/voice_clone",
            json={
                "text": sample_text,
                "language": "en",
                "voice_clone_id": "invalid_id",
            },
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error_code"] == "INVALID_VOICE_CLONE_ID"

    def test_voice_clone_with_emotion(self, client: TestClient, sample_text):
        """Test voice clone with emotion control."""
        response = client.post(
            "/synthesis/voice_clone",
            json={
                "text": sample_text,
                "language": "en",
                "voice_clone_id": "clone_xyz789",
                "emotion": "calm",
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "success"


class TestSpeakersEndpoint:
    """Speakers list endpoint tests."""

    def test_get_speakers_returns_200(self, client: TestClient):
        """Test GET /speakers returns 200 status."""
        response = client.get("/speakers")
        assert response.status_code == 200

    def test_get_speakers_response_structure(self, client: TestClient):
        """Test GET /speakers response structure."""
        response = client.get("/speakers")
        data = response.json()

        assert "speakers" in data
        assert isinstance(data["speakers"], list)

    def test_get_speakers_includes_all_speakers(self, client: TestClient):
        """Test GET /speakers includes all 9 speakers."""
        response = client.get("/speakers")
        data = response.json()

        speaker_ids = [s["speaker_id"] for s in data["speakers"]]
        assert len(speaker_ids) == 9

        expected_speakers = [f"speaker_{i:03d}" for i in range(1, 10)]
        for speaker_id in expected_speakers:
            assert speaker_id in speaker_ids

    def test_speaker_info_structure(self, client: TestClient):
        """Test speaker info structure."""
        response = client.get("/speakers")
        data = response.json()

        for speaker in data["speakers"]:
            assert "speaker_id" in speaker
            assert "name" in speaker
            assert "gender" in speaker
            assert "age_approximate" in speaker
            assert "accent" in speaker


class TestAudioManagement:
    """Audio file management endpoint tests."""

    def test_audio_list_returns_200(self, client: TestClient):
        """Test GET /audio/list returns 200 status."""
        response = client.get("/audio/list")
        assert response.status_code == 200

    def test_audio_list_response_structure(self, client: TestClient):
        """Test GET /audio/list response structure."""
        response = client.get("/audio/list")
        data = response.json()

        assert "total_files" in data
        assert "total_size_mb" in data
        assert "files" in data
        assert isinstance(data["files"], list)

    def test_audio_list_after_synthesis(self, client: TestClient, sample_text, valid_speaker_id):
        """Test audio list includes synthesized files."""
        # Generate audio
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": sample_text,
                "language": "en",
                "speaker_id": valid_speaker_id,
            },
        )
        assert response.status_code == 200

        # List audio files
        response = client.get("/audio/list")
        assert response.status_code == 200

        data = response.json()
        assert data["total_files"] > 0
        assert len(data["files"]) > 0

    def test_audio_file_info_structure(self, client: TestClient, sample_text, valid_speaker_id):
        """Test audio file info structure."""
        # Generate audio
        response = client.post(
            "/synthesis/custom_voice",
            json={
                "text": sample_text,
                "language": "en",
                "speaker_id": valid_speaker_id,
            },
        )
        assert response.status_code == 200
        synthesis_data = response.json()

        # Get audio file info
        response = client.get("/audio/list")
        data = response.json()

        if len(data["files"]) > 0:
            file_info = data["files"][0]
            assert "audio_id" in file_info
            assert "filename" in file_info
            assert "path" in file_info
            assert "size_bytes" in file_info
            assert "duration_seconds" in file_info
            assert "created_at" in file_info

    def test_get_audio_file_returns_400_for_invalid_id(self, client: TestClient):
        """Test GET /audio/{audio_id} returns 404 for invalid ID."""
        response = client.get("/audio/nonexistent123")
        assert response.status_code == 404

    def test_delete_audio_file_returns_400_for_invalid_id(self, client: TestClient):
        """Test DELETE /audio/{audio_id} returns 404 for invalid ID."""
        response = client.delete("/audio/nonexistent123")
        assert response.status_code == 404
