"""Health and status check endpoints."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from src.config import settings
from src.api.schemas import HealthResponse, ModelsResponse, ModelInfo
from src.models.model_manager import ModelManager

router = APIRouter(tags=["health"])

# Global model manager (will be initialized in main app)
model_manager: ModelManager = None


def get_model_manager() -> ModelManager:
    """Dependency to get model manager."""
    global model_manager
    if model_manager is None:
        model_manager = ModelManager()
    return model_manager


@router.get("/health", response_model=HealthResponse, summary="서버 상태 확인")
async def health_check() -> HealthResponse:
    """
    Check API server health.

    Returns:
        Health status with timestamp
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc),
        version=settings.API_VERSION,
    )


@router.get("/models", response_model=ModelsResponse, summary="사용 가능한 모델 목록 조회")
async def get_models(manager: ModelManager = Depends(get_model_manager)) -> ModelsResponse:
    """
    Get list of available models and their status.

    Args:
        manager: Model manager instance

    Returns:
        List of available models
    """
    models_info = manager.get_available_models()

    models = []
    for model_id, info in models_info.items():
        model = ModelInfo(
            id=info["id"],
            name=info["name"],
            size_gb=info["size_gb"],
            loaded=info["loaded"],
            languages=info.get("languages", settings.SUPPORTED_LANGUAGES),
            features=info.get("features", []),
            available_speakers=info.get("available_speakers"),
            max_reference_duration_seconds=info.get("max_reference_duration_seconds"),
        )
        models.append(model)

    return ModelsResponse(models=models)
