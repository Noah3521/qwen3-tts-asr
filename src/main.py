"""FastAPI application for Qwen3-TTS API Server."""
import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from src.config import settings
from src.core.errors import TtsException
from src.api.routes import health, synthesis, speakers, audio
from src.models.model_manager import ModelManager
from src.models.aligner_manager import AlignerManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
)
logger = logging.getLogger(__name__)

# Global managers
model_manager: ModelManager = None
aligner_manager: AlignerManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    global model_manager, aligner_manager

    # Startup
    logger.info("Starting Qwen3-TTS API Server...")
    model_manager = ModelManager()
    aligner_manager = AlignerManager()
    health.model_manager = model_manager
    synthesis.model_manager = model_manager
    synthesis.aligner_manager = aligner_manager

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
    description=(
        "Qwen3-TTS 모델 기반 음성 합성(Text-to-Speech) REST API 서버입니다.\n\n"
        "## 주요 기능\n"
        "- **Voice Design** — 자연어 음성 설명으로 새로운 음성 생성\n"
        "- **Custom Voice** — 사전 정의된 화자 프리셋으로 합성\n"
        "- **Voice Clone** — 참조 오디오를 이용한 음성 복제\n"
        "- **All-in-One** — 음성 합성 + 글자 단위 타임스탬프 + SRT 자막을 한번에\n\n"
        "## 지원 언어\n"
        "중국어(zh), 영어(en), 일본어(ja), 한국어(ko), 독일어(de), "
        "프랑스어(fr), 러시아어(ru), 포르투갈어(pt), 스페인어(es), 이탈리아어(it)\n\n"
        "## 글자 단위 타임스탬프\n"
        "CJK 언어(한/중/일)는 글자 단위, 그 외 언어는 단어 단위 타임스탬프를 반환합니다."
    ),
    version=settings.API_VERSION,
    lifespan=lifespan,
    openapi_tags=[
        {"name": "health", "description": "서버 상태 확인 및 모델 정보 조회"},
        {"name": "synthesis", "description": "음성 합성 (TTS) 엔드포인트"},
        {"name": "speakers", "description": "화자 프리셋 목록 및 음성 복제 관리"},
        {"name": "audio", "description": "생성된 오디오 파일 조회/다운로드/삭제"},
    ],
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


def get_error_code_from_validation_error(exc: RequestValidationError) -> str:
    """Map Pydantic validation errors to specific error codes."""
    for error in exc.errors():
        # loc is a tuple of field names, may include 'body' prefix
        loc = error.get("loc", ())
        # Get the actual field name (skip 'body' if present)
        field = None
        for item in loc:
            if item != "body":
                field = item
                break

        # voice_description specific errors
        if field == "voice_description":
            return "INVALID_VOICE_DESCRIPTION"

        # text specific errors
        if field == "text":
            return "INVALID_TEXT"

        # language specific errors
        if field == "language":
            return "INVALID_LANGUAGE"

        # speed/temperature errors
        if field in ["speed", "temperature"]:
            return "INVALID_PARAMETER"

    return "INVALID_REQUEST"


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    # Get specific error code
    error_code = get_error_code_from_validation_error(exc)

    # Convert errors to JSON-serializable format
    errors = []
    for error in exc.errors():
        error_dict = {
            "field": ".".join(str(loc) for loc in error.get("loc", [])),
            "type": error.get("type", "unknown"),
            "message": error.get("msg", "Validation error")
        }
        errors.append(error_dict)

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "status": "error",
            "error_code": error_code,
            "message": errors[0]["message"] if errors else "Validation error",
            "details": errors,
            "request_id": getattr(request.state, "request_id", "unknown"),
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions (404, etc)."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error_code": "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR",
            "message": exc.detail or "HTTP error",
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
