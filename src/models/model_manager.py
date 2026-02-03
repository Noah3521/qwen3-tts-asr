"""Model manager for loading and managing Qwen3-TTS models."""
import logging
from typing import Dict, Optional, Any
from pathlib import Path
import time
from threading import Lock
import numpy as np
from src.config import settings
from src.core.errors import ModelNotFoundException, ModelNotLoadedException

logger = logging.getLogger(__name__)

# Try to import transformers for real model support
try:
    from transformers import AutoModel, AutoTokenizer
    HAS_TRANSFORMERS = True
except ImportError:
    HAS_TRANSFORMERS = False
    logger.warning("transformers not installed - will use mock audio")

# Try to import torch for real model inference
try:
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    torch = None
    logger.debug("torch not installed - will use mock audio")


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

            logger.info(f"Loading model {model_id}")

            # Try to load real model if transformers is available
            if HAS_TRANSFORMERS:
                weights_path = self._find_model_weights(model_id)
                if weights_path and weights_path.exists():
                    try:
                        model = self._load_real_model(model_id, weights_path)
                        self.models[model_id] = model
                        self.model_load_times[model_id] = time.time()
                        self.model_last_used[model_id] = time.time()
                        logger.info(f"Successfully loaded real model {model_id} from {weights_path}")
                        return model
                    except Exception as e:
                        logger.warning(f"Failed to load real model {model_id}: {e}, falling back to mock")
                else:
                    logger.debug(f"Model weights not found for {model_id}, using mock model")
            else:
                logger.debug(f"transformers not available, using mock model for {model_id}")

            # Fall back to mock model
            model = self._create_mock_model(model_id)
            self.models[model_id] = model
            self.model_load_times[model_id] = time.time()
            self.model_last_used[model_id] = time.time()

            logger.info(f"Successfully loaded model {model_id} (mock mode)")
            return model

    def _find_model_weights(self, model_id: str) -> Optional[Path]:
        """
        Find model weights directory, checking multiple locations.

        Args:
            model_id: Model ID to find

        Returns:
            Path to model weights directory, or None if not found
        """
        model_name = settings.AVAILABLE_MODELS[model_id]["name"]
        weights_dir = settings.get_model_weights_dir()

        # Check 1: Simple path (direct model directory)
        simple_path = weights_dir / model_name
        if simple_path.exists():
            logger.debug(f"Found model weights at simple path: {simple_path}")
            return simple_path

        # Check 2: HuggingFace cache structure (models--Org--ModelName/snapshots/hash)
        # The Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign becomes models--Qwen--Qwen3-TTS-12Hz-1.7B-VoiceDesign
        hf_cache_dir = weights_dir / f"models--Qwen--{model_name}"
        if hf_cache_dir.exists():
            # Find the snapshot directory
            snapshots_dir = hf_cache_dir / "snapshots"
            if snapshots_dir.exists():
                snapshot_dirs = list(snapshots_dir.iterdir())
                if snapshot_dirs:
                    model_path = snapshot_dirs[0]  # Use first snapshot
                    logger.debug(f"Found model weights at HF cache path: {model_path}")
                    return model_path

        logger.debug(f"Model weights not found for {model_id}")
        return None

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

    def _load_real_model(self, model_id: str, weights_path: Path) -> Dict[str, Any]:
        """
        Load real Qwen3-TTS model using qwen-tts library.

        Args:
            model_id: Model ID
            weights_path: Path to model weights directory

        Returns:
            Loaded model object with transformer components

        Raises:
            Exception: If model loading fails
        """
        try:
            import torch
            from qwen_tts import Qwen3TTSModel

            model_path = str(weights_path)
            logger.info(f"Loading Qwen3-TTS model from {model_path}")

            # Load using qwen-tts library
            model = Qwen3TTSModel.from_pretrained(
                model_path,
                device_map="cpu" if not torch.cuda.is_available() else "cuda:0",
                dtype=torch.float32,
            )

            return {
                "id": model_id,
                "config": settings.AVAILABLE_MODELS[model_id],
                "mock": False,
                "model": model,
                "model_path": model_path,
                "framework": "qwen-tts",
            }
        except ImportError:
            logger.error("qwen-tts library not installed. Install with: pip install qwen-tts")
            raise RuntimeError("qwen-tts library required for real model loading")
        except Exception as e:
            logger.error(f"Error loading real model {model_id} from {weights_path}: {e}")
            raise

    def synthesize(
        self,
        model_id: str,
        text: str,
        language: str = "en",
        voice_description: Optional[str] = None,
        speaker_id: Optional[str] = None,
        speed: float = 1.0,
        temperature: float = 0.7,
    ) -> np.ndarray:
        """
        Synthesize speech using a loaded model.

        Args:
            model_id: Model ID to use
            text: Text to synthesize
            language: Language code
            voice_description: Natural language voice description
            speaker_id: Speaker ID for custom voice
            speed: Speech speed (0.5-2.0)
            temperature: Sampling temperature (0.0-2.0)

        Returns:
            Audio samples as numpy array

        Raises:
            ModelNotFoundException: If model doesn't exist
            ModelNotLoadedException: If model not loaded
        """
        if model_id not in settings.AVAILABLE_MODELS:
            raise ModelNotFoundException(model_id)

        # Ensure model is loaded
        if model_id not in self.models:
            self.load_model(model_id)

        model = self.models[model_id]

        # If real model is available, use it
        if not model.get("mock", True):
            try:
                return self._real_synthesize(
                    model=model,
                    text=text,
                    language=language,
                    voice_description=voice_description,
                    speaker_id=speaker_id,
                    speed=speed,
                    temperature=temperature,
                )
            except Exception as e:
                logger.warning(f"Real synthesis failed: {e}, falling back to mock")
                return self._mock_synthesize(text, speed)
        else:
            # Use mock synthesis
            return self._mock_synthesize(text, speed)

    def _real_synthesize(
        self,
        model: Dict[str, Any],
        text: str,
        language: str,
        voice_description: Optional[str],
        speaker_id: Optional[str],
        speed: float,
        temperature: float,
    ) -> np.ndarray:
        """
        Real synthesis using Qwen3-TTS model.

        Args:
            model: Loaded model dict
            text: Text to synthesize
            language: Language code
            voice_description: Natural language voice description
            speaker_id: Speaker ID
            speed: Speech speed
            temperature: Sampling temperature

        Returns:
            Audio samples as numpy array
        """
        try:
            qwen_model = model.get("model")
            framework = model.get("framework", "")

            if qwen_model is None:
                logger.error("Model not properly loaded")
                return self._mock_synthesize(text, speed)

            # Map language code to full name
            language_map = {
                "zh": "Chinese",
                "en": "English",
                "ja": "Japanese",
                "ko": "Korean",
                "de": "German",
                "fr": "French",
                "ru": "Russian",
                "pt": "Portuguese",
                "es": "Spanish",
                "it": "Italian",
            }
            full_language = language_map.get(language, "English")

            # Generate using qwen-tts library
            if voice_description:
                # Voice Design mode
                logger.debug(f"Generating voice design: {voice_description[:50]}...")
                wavs, sr = qwen_model.generate_voice_design(
                    text=text,
                    instruct=voice_description,
                    language=full_language,
                    non_streaming_mode=True,
                    temperature=temperature,
                )
            elif speaker_id:
                # Custom Voice mode
                logger.debug(f"Generating custom voice with speaker: {speaker_id}")
                wavs, sr = qwen_model.generate_custom_voice(
                    text=text,
                    speaker=speaker_id,
                    language=full_language,
                    non_streaming_mode=True,
                    temperature=temperature,
                )
            else:
                # Default voice design with neutral description
                logger.debug("Generating with default voice")
                wavs, sr = qwen_model.generate_voice_design(
                    text=text,
                    instruct="A natural and clear voice.",
                    language=full_language,
                    non_streaming_mode=True,
                    temperature=temperature,
                )

            # Convert to float32 if needed
            audio = np.array(wavs[0], dtype=np.float32)

            # Normalize audio to [-1, 1] range
            if audio.size > 0:
                max_val = np.abs(audio).max()
                if max_val > 0:
                    audio = audio / (max_val + 1e-7)

            # Apply speed adjustment if needed
            if speed != 1.0 and speed > 0:
                audio = self._adjust_speed(audio, speed)

            logger.debug(f"Generated audio: {audio.shape}, sr: {sr}")
            return audio

        except Exception as e:
            logger.error(f"Real synthesis error: {e}")
            raise

    def _mock_synthesize(self, text: str, speed: float = 1.0) -> np.ndarray:
        """
        Generate mock audio (fallback for real synthesis).

        Args:
            text: Text (for duration estimation)
            speed: Speech speed (0.5-2.0)

        Returns:
            Mock audio samples as numpy array
        """
        # Estimate duration: ~150 chars per second at normal speech
        estimated_duration = max(0.5, len(text) / 150.0 / speed)

        # Generate mock audio (440Hz sine wave for now)
        sample_rate = 24000
        samples = int(sample_rate * estimated_duration)
        t = np.linspace(0, estimated_duration, samples)
        audio = np.sin(2 * np.pi * 440 * t).astype(np.float32) * 0.3

        return audio

    def _adjust_speed(self, audio: np.ndarray, speed: float) -> np.ndarray:
        """
        Adjust audio playback speed by resampling.

        Args:
            audio: Audio samples
            speed: Speed factor (0.5-2.0)

        Returns:
            Speed-adjusted audio samples
        """
        if speed == 1.0:
            return audio

        # Resample to change speed
        new_length = int(len(audio) / speed)
        if new_length > 0:
            indices = np.linspace(0, len(audio) - 1, new_length)
            return np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)
        return audio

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
