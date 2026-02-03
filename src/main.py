"""FastAPI application for Qwen3-TTS API Server."""
import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from src.config import settings
from src.core.errors import TtsException
from src.api.routes import health, synthesis, speakers, audio
from src.models.model_manager import ModelManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
)
logger = logging.getLogger(__name__)

# Global model manager
model_manager: ModelManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    global model_manager

    # Startup
    logger.info("Starting Qwen3-TTS API Server...")
    model_manager = ModelManager()
    health.model_manager = model_manager
    synthesis.model_manager = model_manager

    # Load models on startup if configured
    for model_id in settings.MODEL_AUTO_LOAD_ON_STARTUP:
        try:
            logger.info(f"Auto-loading model: {model_id}")
            model_manager.load_model(model_id)
        except Exception as e:
            logger.warning(f"Failed to auto-load model {model_id}: {e}")

    logger.info("API Server started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Qwen3-TTS API Server...")
    logger.info("API Server shut down")


# Create FastAPI application
app = FastAPI(
    title="Qwen3-TTS API Server",
    description="Production-ready REST API for Qwen3-TTS text-to-speech models",
    version=settings.API_VERSION,
    lifespan=lifespan,
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Add request ID to all requests."""
    request_id = str(uuid.uuid4())[:12]
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id

    return response


@app.exception_handler(TtsException)
async def tts_exception_handler(request: Request, exc: TtsException):
    """Handle TTS exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error_code": exc.error_code,
            "message": exc.message,
            "request_id": getattr(request.state, "request_id", "unknown"),
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "status": "error",
            "error_code": "INVALID_REQUEST",
            "message": "Invalid request format",
            "details": exc.errors(),
            "request_id": getattr(request.state, "request_id", "unknown"),
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(f"Unexpected error: {exc}", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "error_code": "INTERNAL_ERROR",
            "message": "Internal server error",
            "request_id": getattr(request.state, "request_id", "unknown"),
        },
    )


# Include routers
app.include_router(health.router)
app.include_router(synthesis.router)
app.include_router(speakers.router)
app.include_router(audio.router)

# For testing
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.API_HOST,
        port=settings.API_PORT,
        workers=settings.API_WORKERS,
    )
