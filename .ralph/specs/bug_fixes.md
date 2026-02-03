# Qwen3-TTS API - Bug Fix Documentation

## Overview

5개의 테스트 실패가 발생했습니다. 모두 Pydantic v2 호환성 문제 및 에러 응답 직렬화 문제입니다.

**Current Status:**
- ✅ Tests Passed: 116/121 (95%)
- ❌ Tests Failed: 5 (4%)

---

## Issue #1: JSON Serialization Error in Error Responses

### 문제 설명

**Error Message:**
```
TypeError: Object of type ValueError is not JSON serializable
```

**Failing Tests:**
- test_get_health_has_valid_timestamp
- test_error_response_structure
- test_voice_design_with_empty_text
- test_voice_design_with_invalid_language

**Root Cause:**

`src/main.py`의 `validation_exception_handler`에서 Pydantic ValidationError 객체를 그대로 JSON으로 변환하려고 함.

```python
# src/main.py - Line 90 (PROBLEMATIC)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={
            "status": "error",
            "error_code": "INVALID_REQUEST",
            "message": str(exc),  # ← This contains non-serializable objects
            "details": exc.errors()  # ← This may contain ValueError objects
        }
    )
```

### 해결 방안

**파일:** `src/main.py`

**변경 사항:**

```python
# OLD CODE (Line 90-96)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={
            "status": "error",
            "error_code": "INVALID_REQUEST",
            "message": str(exc),
            "details": exc.errors()
        }
    )

# NEW CODE
async def validation_exception_handler(request: Request, exc: RequestValidationError):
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
        status_code=400,
        content={
            "status": "error",
            "error_code": "INVALID_REQUEST",
            "message": "Request validation failed",
            "details": errors,
            "request_id": request.state.request_id if hasattr(request.state, 'request_id') else None
        }
    )
```

**Explanation:**
- Pydantic ValidationError를 직접 JSON으로 변환하지 않음
- 에러 정보를 명시적으로 추출하여 JSON-serializable 형식으로 변환
- 각 에러의 필드, 타입, 메시지만 추출

---

## Issue #2: Pydantic V2 Validator Migration

### 문제 설명

**Warning Messages:**
```
DeprecationWarning: Pydantic V1 style `@validator` validators are deprecated.
You should migrate to Pydantic V2 style `@field_validator` validators
```

**File:** `src/api/schemas.py`

**Affected Validators:**
- Line 54: `@validator("language")` in VoiceDesignRequest
- Line 85: `@validator("language")` in CustomVoiceRequest
- Line 91: `@validator("emotion")` in CustomVoiceRequest
- Line 145: `@validator("language")` in VoiceCloneRequest
- Line 173: `@validator("language")` in VoiceCloneUploadRequest
- Line 179: `@validator("emotion")` in VoiceCloneUploadRequest

### 해결 방안

**파일:** `src/api/schemas.py`

**Step 1: 임포트 변경 (Line 1-10)**

```python
# OLD
from pydantic import BaseModel, validator

# NEW
from pydantic import BaseModel, field_validator, ConfigDict
```

**Step 2: 클래스 설정 추가 (각 모델 클래스 내)**

```python
# OLD (No config)
class VoiceDesignRequest(BaseModel):
    text: str
    language: str

# NEW (With ConfigDict)
class VoiceDesignRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str
    language: str
```

**Step 3: Validator 마이그레이션 (예시)**

```python
# OLD STYLE (Line 54)
@validator("language")
def validate_language(cls, v):
    if not v:
        raise ValueError("language cannot be empty")
    normalized = normalize_language(v)
    if normalized not in SUPPORTED_LANGUAGES:
        raise ValueError(f"language must be one of {SUPPORTED_LANGUAGES}")
    return normalized

# NEW STYLE
@field_validator("language")
@classmethod
def validate_language(cls, v: str) -> str:
    if not v:
        raise ValueError("language cannot be empty")
    normalized = normalize_language(v)
    if normalized not in SUPPORTED_LANGUAGES:
        raise ValueError(f"language must be one of {SUPPORTED_LANGUAGES}")
    return normalized
```

**Complete Updated VoiceDesignRequest:**

```python
from pydantic import BaseModel, field_validator, ConfigDict

class VoiceDesignRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str
    language: str
    voice_description: str
    speed: float = 1.0
    temperature: float = 0.7
    model_id: str = "voice_design"

    @field_validator("text")
    @classmethod
    def validate_text(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("text cannot be empty")
        if len(v) > 1000:
            raise ValueError("text cannot exceed 1000 characters")
        return v.strip()

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if not v:
            raise ValueError("language cannot be empty")
        normalized = normalize_language(v)
        if normalized not in SUPPORTED_LANGUAGES:
            raise ValueError(f"language must be one of {SUPPORTED_LANGUAGES}")
        return normalized

    @field_validator("voice_description")
    @classmethod
    def validate_voice_description(cls, v: str) -> str:
        if len(v) < 20:
            raise ValueError("voice_description must be at least 20 characters")
        if len(v) > 500:
            raise ValueError("voice_description cannot exceed 500 characters")
        return v

    @field_validator("speed")
    @classmethod
    def validate_speed(cls, v: float) -> float:
        if v < 0.5 or v > 2.0:
            raise ValueError("speed must be between 0.5 and 2.0")
        return v

    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        if v < 0.1 or v > 1.0:
            raise ValueError("temperature must be between 0.1 and 1.0")
        return v
```

**Apply to all schemas in src/api/schemas.py:**
- VoiceDesignRequest (Line ~40)
- CustomVoiceRequest (Line ~70)
- VoiceCloneRequest (Line ~120)
- VoiceCloneUploadRequest (Line ~150)
- VoiceCloneCreatePromptRequest (Line ~180)

---

## Issue #3: Error Code Mismatch in Validation

### 문제 설명

**Failing Test:**
- test_voice_design_with_short_description

**Error:**
```
AssertionError: assert 'INVALID_REQUEST' == 'INVALID_VOICE_DESCRIPTION'
```

**Root Cause:**

Pydantic 검증 에러가 모두 `INVALID_REQUEST`로 처리되고 있음. 더 구체적인 에러 코드가 필요함.

### 해결 방안

**Option 1: Custom Exception Handler (권장)**

`src/main.py`에 검증 에러를 분석하는 로직 추가:

```python
def get_error_code_from_validation_error(exc: RequestValidationError) -> str:
    """Map Pydantic validation errors to specific error codes."""

    for error in exc.errors():
        field = error.get("loc", (None,))[0]
        msg = error.get("msg", "").lower()

        # voice_description specific errors
        if field == "voice_description":
            if "at least 20" in msg:
                return "INVALID_VOICE_DESCRIPTION"
            return "INVALID_VOICE_DESCRIPTION"

        # text specific errors
        if field == "text":
            if "empty" in msg:
                return "INVALID_TEXT"
            return "INVALID_TEXT"

        # language specific errors
        if field == "language":
            return "INVALID_LANGUAGE"

        # speed/temperature errors
        if field in ["speed", "temperature"]:
            return "INVALID_PARAMETER"

    return "INVALID_REQUEST"


# Update validation_exception_handler
async def validation_exception_handler(request: Request, exc: RequestValidationError):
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
        status_code=400,
        content={
            "status": "error",
            "error_code": error_code,
            "message": errors[0]["message"] if errors else "Validation error",
            "details": errors,
            "request_id": request.state.request_id if hasattr(request.state, 'request_id') else None
        }
    )
```

**Option 2: Custom Pydantic Validator with Error Details**

각 스키마에서 더 명확한 에러 메시지 사용:

```python
@field_validator("voice_description")
@classmethod
def validate_voice_description(cls, v: str) -> str:
    if len(v) < 20:
        # Include error code in message for easier parsing
        raise ValueError("INVALID_VOICE_DESCRIPTION: voice_description must be at least 20 characters")
    if len(v) > 500:
        raise ValueError("INVALID_VOICE_DESCRIPTION: voice_description cannot exceed 500 characters")
    return v
```

---

## Implementation Steps

### Step 1: Fix src/config.py ✅ (Already Done)
```python
# Change line 5
from pydantic_settings import BaseSettings
```

### Step 2: Fix src/main.py (Priority: HIGH)

1. Add import: `from src.api.schemas import SUPPORTED_LANGUAGES`
2. Add function: `get_error_code_from_validation_error()`
3. Update: `validation_exception_handler()` function

**Estimated Changes:** 30-40 lines

### Step 3: Fix src/api/schemas.py (Priority: HIGH)

1. Update imports (Line 1-5)
2. Add `ConfigDict` to all request models (6 models)
3. Convert all `@validator` to `@field_validator` (6+ validators)

**Estimated Changes:** 50-70 lines

### Step 4: Verify with Tests

```bash
cd "/Users/june/Desktop/qwen3 tts/my-project"
pip3 install pydantic-settings
python3 -m pytest tests/integration/test_api_endpoints.py::TestErrorHandling -v
python3 -m pytest tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis -v
```

---

## Testing Validation

### Before Fix
```
FAILED tests/integration/test_api_endpoints.py::TestHealthEndpoints::test_get_health_has_valid_timestamp
FAILED tests/integration/test_api_endpoints.py::TestErrorHandling::test_error_response_structure
FAILED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_empty_text
FAILED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_invalid_language
FAILED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_short_description
```

### Expected After Fix
```
PASSED tests/integration/test_api_endpoints.py::TestHealthEndpoints::test_get_health_has_valid_timestamp
PASSED tests/integration/test_api_endpoints.py::TestErrorHandling::test_error_response_structure
PASSED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_empty_text
PASSED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_invalid_language
PASSED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_short_description

===== 121 passed in 0.5s =====
```

---

## Pydantic V2 Migration Reference

### Key Changes:
| V1 | V2 |
|----|-----|
| `from pydantic import validator` | `from pydantic import field_validator` |
| `@validator("field")` | `@field_validator("field")` |
| `def method(cls, v)` | `@classmethod def method(cls, v)` |
| `class Config:` | `model_config = ConfigDict(...)` |
| `BaseSettings` | `from pydantic_settings import BaseSettings` |

### ConfigDict Options:
```python
from pydantic import ConfigDict

model_config = ConfigDict(
    str_strip_whitespace=True,        # Strip whitespace from strings
    validate_assignment=True,         # Validate on assignment
    arbitrary_types_allowed=False,    # Disallow arbitrary types
    json_schema_extra={...}          # Add to JSON schema
)
```

---

## Summary

| Issue | Type | Fix | Files | Effort |
|-------|------|-----|-------|--------|
| JSON Serialization | Bug | Update error handler | src/main.py | 30min |
| Pydantic V1 Validators | Deprecation | Migrate to V2 | src/api/schemas.py | 20min |
| Error Code Mapping | Bug | Add error code logic | src/main.py | 15min |
| **Total** | | | 2 files | **65min** |

---

## Rollback Instructions (if needed)

```bash
# Revert last commit
git reset --hard HEAD~1

# Or revert specific file
git checkout HEAD -- src/main.py
git checkout HEAD -- src/api/schemas.py
```

---

## Verification Commands

```bash
# Run specific failing tests
python3 -m pytest tests/integration/test_api_endpoints.py::TestErrorHandling::test_error_response_structure -v
python3 -m pytest tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_short_description -v

# Run all tests
python3 -m pytest tests/ -v

# Check for deprecation warnings
python3 -m pytest tests/ -v -W error::DeprecationWarning
```

---

## Next Steps After Fix

1. ✅ Apply all changes to src/main.py and src/api/schemas.py
2. ✅ Run full test suite: `pytest tests/ -v`
3. ✅ Verify 121/121 tests pass
4. ✅ Commit: `git commit -m "fix: resolve pydantic v2 compatibility and error serialization issues"`
5. ✅ Test API server: `python3 -m uvicorn src.main:app --reload`
6. ✅ Mark fix_plan.md tasks as complete

---

## Additional Resources

- Pydantic V2 Migration Guide: https://docs.pydantic.dev/latest/concepts/models/#field-validator
- Pydantic V2 Settings: https://docs.pydantic-settings.dev/
- FastAPI Error Handling: https://fastapi.tiangolo.com/tutorial/handling-errors/
