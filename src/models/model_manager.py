"""Model manager for loading and managing Qwen3-TTS models."""
import logging
from typing import Dict, Optional, Any
from pathlib import Path
import time
from threading import Lock
from src.config import settings
from src.core.errors import ModelNotFoundException, ModelNotLoadedException

logger = logging.getLogger(__name__)


class ModelManager:
    """Manages Qwen3-TTS model loading and lifecycle."""

    def __init__(self):
        """Initialize model manager."""
        self.models: Dict[str, Any] = {}
        self.model_load_times: Dict[str, float] = {}
        self.model_last_used: Dict[str, float] = {}
        self.lock = Lock()
        self.unload_timeout = settings.MODEL_UNLOAD_TIMEOUT_MINUTES * 60  # Convert to seconds

    def get_available_models(self) -> Dict[str, Dict[str, Any]]:
        """
        Get list of available models.

        Returns:
            Dict of model info
        """
        models_info = {}
        for model_id, config in settings.AVAILABLE_MODELS.items():
            is_loaded = model_id in self.models
            models_info[model_id] = {
                **config,
                "loaded": is_loaded,
                "languages": settings.SUPPORTED_LANGUAGES,
            }
        return models_info

    def is_model_loaded(self, model_id: str) -> bool:
        """
        Check if model is loaded.

        Args:
            model_id: Model ID to check

        Returns:
            True if loaded, False otherwise
        """
        if model_id not in settings.AVAILABLE_MODELS:
            raise ModelNotFoundException(model_id)

        return model_id in self.models

    def load_model(self, model_id: str) -> Any:
        """
        Load a model.

        Args:
            model_id: Model ID to load

        Returns:
            Loaded model object

        Raises:
            ModelNotFoundException: If model doesn't exist
            ModelNotLoadedException: If model weights not found
        """
        if model_id not in settings.AVAILABLE_MODELS:
            raise ModelNotFoundException(model_id)

        with self.lock:
            # Return cached model if already loaded
            if model_id in self.models:
                self.model_last_used[model_id] = time.time()
                logger.debug(f"Model {model_id} already loaded, using cached version")
                return self.models[model_id]

            # In MVP, we don't have actual model loading
            # This is a placeholder that will be implemented when actual models are available
            logger.info(f"Loading model {model_id}")

            # Check if model weights exist (for future implementation)
            weights_path = settings.get_model_weights_dir() / settings.AVAILABLE_MODELS[model_id]["name"]
            if not weights_path.exists():
                logger.warning(f"Model weights not found at {weights_path}")
                # For MVP, we'll allow missing weights and return a mock model
                # In production, this would raise ModelNotLoadedException

            # Create a mock model object for MVP (to be replaced with actual models)
            model = self._create_mock_model(model_id)

            self.models[model_id] = model
            self.model_load_times[model_id] = time.time()
            self.model_last_used[model_id] = time.time()

            logger.info(f"Successfully loaded model {model_id}")
            return model

    def unload_model(self, model_id: str) -> bool:
        """
        Unload a model.

        Args:
            model_id: Model ID to unload

        Returns:
            True if successful, False otherwise
        """
        with self.lock:
            if model_id in self.models:
                try:
                    del self.models[model_id]
                    if model_id in self.model_load_times:
                        del self.model_load_times[model_id]
                    if model_id in self.model_last_used:
                        del self.model_last_used[model_id]

                    logger.info(f"Unloaded model {model_id}")
                    return True
                except Exception as e:
                    logger.error(f"Error unloading model {model_id}: {e}")
                    return False

            return False

    def unload_inactive_models(self) -> int:
        """
        Unload models that haven't been used recently.

        Returns:
            Number of models unloaded
        """
        current_time = time.time()
        unloaded_count = 0

        with self.lock:
            for model_id in list(self.models.keys()):
                last_used = self.model_last_used.get(model_id, current_time)
                if current_time - last_used > self.unload_timeout:
                    if self.unload_model(model_id):
                        unloaded_count += 1

        return unloaded_count

    def get_model_status(self, model_id: str) -> Dict[str, Any]:
        """
        Get status of a model.

        Args:
            model_id: Model ID

        Returns:
            Status dict
        """
        if model_id not in settings.AVAILABLE_MODELS:
            raise ModelNotFoundException(model_id)

        is_loaded = model_id in self.models
        load_time = self.model_load_times.get(model_id)
        last_used = self.model_last_used.get(model_id)

        return {
            "model_id": model_id,
            "loaded": is_loaded,
            "load_time": load_time,
            "last_used": last_used,
            "size_gb": settings.AVAILABLE_MODELS[model_id]["size_gb"],
        }

    def _create_mock_model(self, model_id: str) -> Dict[str, Any]:
        """
        Create a mock model object for testing/MVP.

        Args:
            model_id: Model ID

        Returns:
            Mock model object
        """
        return {
            "id": model_id,
            "config": settings.AVAILABLE_MODELS[model_id],
            "mock": True,
        }

    def get_loaded_models_info(self) -> Dict[str, Dict[str, Any]]:
        """
        Get info about all loaded models.

        Returns:
            Dict with loaded model info
        """
        with self.lock:
            result = {}
            for model_id in self.models.keys():
                result[model_id] = self.get_model_status(model_id)
            return result
