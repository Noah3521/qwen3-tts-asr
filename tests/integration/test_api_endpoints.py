"""Integration tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Health check endpoint tests."""

    def test_get_health_returns_200(self, client: TestClient):
        """Test GET /health returns 200 status."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_get_health_response_structure(self, client: TestClient):
        """Test GET /health response structure."""
        response = client.get("/health")
        data = response.json()

        assert "status" in data
        assert "timestamp" in data
        assert "version" in data
        assert data["status"] == "healthy"

    def test_get_health_has_valid_timestamp(self, client: TestClient):
        """Test GET /health has valid timestamp."""
        response = client.get("/health")
        data = response.json()

        # Should be ISO format timestamp
        assert "T" in data["timestamp"]
        assert "Z" in data["timestamp"] or "+" in data["timestamp"]

    def test_get_health_has_version(self, client: TestClient):
        """Test GET /health includes version."""
        response = client.get("/health")
        data = response.json()

        assert data["version"] == "1.0.0"

    def test_get_models_returns_200(self, client: TestClient):
        """Test GET /models returns 200 status."""
        response = client.get("/models")
        assert response.status_code == 200

    def test_get_models_response_structure(self, client: TestClient):
        """Test GET /models response structure."""
        response = client.get("/models")
        data = response.json()

        assert "models" in data
        assert isinstance(data["models"], list)

    def test_get_models_includes_all_models(self, client: TestClient):
        """Test GET /models includes all available models."""
        response = client.get("/models")
        data = response.json()

        model_ids = [m["id"] for m in data["models"]]

        expected_models = [
            "voice_design",
            "custom_voice_large",
            "custom_voice_small",
            "voice_clone_large",
            "voice_clone_small",
        ]

        for model_id in expected_models:
            assert model_id in model_ids

    def test_get_models_model_structure(self, client: TestClient):
        """Test model structure in GET /models response."""
        response = client.get("/models")
        data = response.json()

        for model in data["models"]:
            assert "id" in model
            assert "name" in model
            assert "size_gb" in model
            assert "loaded" in model
            assert "languages" in model
            assert "features" in model
            assert isinstance(model["languages"], list)
            assert isinstance(model["features"], list)

    def test_get_models_custom_voice_has_speakers(self, client: TestClient):
        """Test custom_voice model includes available_speakers."""
        response = client.get("/models")
        data = response.json()

        custom_voice_models = [
            m for m in data["models"]
            if "custom_voice" in m["id"]
        ]

        for model in custom_voice_models:
            assert "available_speakers" in model
            assert model["available_speakers"] == 9

    def test_get_models_voice_clone_has_max_duration(self, client: TestClient):
        """Test voice_clone model includes max_reference_duration_seconds."""
        response = client.get("/models")
        data = response.json()

        voice_clone_models = [
            m for m in data["models"]
            if "voice_clone" in m["id"]
        ]

        for model in voice_clone_models:
            assert "max_reference_duration_seconds" in model


class TestRequestIdTracking:
    """Request ID tracking tests."""

    def test_request_has_x_request_id_header(self, client: TestClient):
        """Test response includes X-Request-ID header."""
        response = client.get("/health")
        assert "X-Request-ID" in response.headers

    def test_request_id_is_unique(self, client: TestClient):
        """Test each request gets unique ID."""
        response1 = client.get("/health")
        response2 = client.get("/health")

        id1 = response1.headers.get("X-Request-ID")
        id2 = response2.headers.get("X-Request-ID")

        assert id1 != id2
        assert id1 is not None
        assert id2 is not None

    def test_request_id_format(self, client: TestClient):
        """Test request ID format."""
        response = client.get("/health")
        request_id = response.headers.get("X-Request-ID")

        # Should be a non-empty string
        assert isinstance(request_id, str)
        assert len(request_id) > 0


class TestErrorHandling:
    """Error handling tests."""

    def test_404_not_found(self, client: TestClient):
        """Test 404 error for non-existent endpoint."""
        response = client.get("/nonexistent")
        assert response.status_code == 404

    def test_error_response_structure(self, client: TestClient):
        """Test error response includes required fields."""
        response = client.get("/nonexistent")
        data = response.json()

        assert "status" in data
        assert data["status"] == "error"

    def test_error_response_has_request_id(self, client: TestClient):
        """Test error response includes request ID."""
        response = client.post("/synthesis/voice_design")
        data = response.json()

        assert "request_id" in data

    def test_invalid_json_returns_400(self, client: TestClient):
        """Test invalid JSON returns 400 error."""
        response = client.post(
            "/synthesis/voice_design",
            data="{invalid json}",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 400
