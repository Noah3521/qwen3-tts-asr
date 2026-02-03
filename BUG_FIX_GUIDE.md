# Qwen3-TTS API - Bug Fix Guide

## 📋 Quick Summary

**Current Status:**
- ✅ 116/121 tests passing (95%)
- ❌ 5 tests failing (5%)
- 📊 Failure Type: Pydantic V2 compatibility + JSON serialization

**Estimated Fix Time:** ~45 minutes

---

## 🐛 Failures Overview

### All 5 Failures are Related to 3 Root Causes:

```
┌─ Root Cause #1: JSON Serialization (4 failures)
│  ├─ test_get_health_has_valid_timestamp
│  ├─ test_error_response_structure
│  ├─ test_voice_design_with_empty_text
│  └─ test_voice_design_with_invalid_language
│
├─ Root Cause #2: Error Code Mapping (1 failure)
│  └─ test_voice_design_with_short_description
│
└─ Root Cause #3: Pydantic V2 Deprecation Warnings
   └─ Multiple @validator deprecation warnings
```

---

## 🔧 Fix Instructions

### Fix #1: Pydantic V2 Validator Migration (20 minutes)

**File:** `src/api/schemas.py`

**Step 1:** Update imports (Line 1-5)
```python
# CHANGE FROM:
from pydantic import BaseModel, validator

# CHANGE TO:
from pydantic import BaseModel, field_validator, ConfigDict
```

**Step 2:** Add ConfigDict to each schema class

Example for `VoiceDesignRequest`:
```python
class VoiceDesignRequest(BaseModel):
    # ADD THIS LINE:
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str
    language: str
    voice_description: str
    speed: float = 1.0
    temperature: float = 0.7
    model_id: str = "voice_design"
```

**Step 3:** Migrate all @validator decorators

```python
# CHANGE FROM:
@validator("language")
def validate_language(cls, v):
    ...

# CHANGE TO:
@field_validator("language")
@classmethod
def validate_language(cls, v: str) -> str:
    ...
```

**Classes to Update (6 total):**
1. VoiceDesignRequest (around line 40)
2. CustomVoiceRequest (around line 70)
3. VoiceCloneRequest (around line 120)
4. VoiceCloneUploadRequest (around line 150)
5. VoiceCloneCreatePromptRequest (around line 180)
6. Any other schema classes

---

### Fix #2: JSON Serialization Error Handler (15 minutes)

**File:** `src/main.py`

**Step 1:** Add helper function (after imports, before FastAPI app creation)

```python
def get_error_code_from_validation_error(exc: RequestValidationError) -> str:
    """Map Pydantic validation errors to specific error codes."""
    for error in exc.errors():
        field = error.get("loc", (None,))[0]
        msg = error.get("msg", "").lower()

        # voice_description specific errors
        if field == "voice_description":
            if "at least 20" in msg or "characters" in msg:
                return "INVALID_VOICE_DESCRIPTION"
            return "INVALID_VOICE_DESCRIPTION"

        # text specific errors
        if field == "text":
            if "empty" in msg or "cannot" in msg:
                return "INVALID_TEXT"
            return "INVALID_TEXT"

        # language specific errors
        if field == "language":
            return "INVALID_LANGUAGE"

        # speed/temperature errors
        if field in ["speed", "temperature"]:
            return "INVALID_PARAMETER"

    return "INVALID_REQUEST"
```

**Step 2:** Update validation_exception_handler function (around line 88)

```python
# CHANGE FROM:
@app.exception_handler(RequestValidationError)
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

# CHANGE TO:
@app.exception_handler(RequestValidationError)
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

    request_id = getattr(request.state, "request_id", None) if hasattr(request, "state") else None

    return JSONResponse(
        status_code=400,
        content={
            "status": "error",
            "error_code": error_code,
            "message": errors[0]["message"] if errors else "Validation error",
            "details": errors,
            "request_id": request_id
        }
    )
```

---

## ✅ Verification Steps

### Step 1: Verify imports are correct

```bash
cd "/Users/june/Desktop/qwen3 tts/my-project"
python3 -c "from src.config import settings; print('✅ config.py imports OK')"
python3 -c "from src.api.schemas import VoiceDesignRequest; print('✅ schemas.py imports OK')"
python3 -c "from src.main import app; print('✅ main.py imports OK')"
```

### Step 2: Run specific failing tests

```bash
# Run the 5 failing tests
python3 -m pytest \
  tests/integration/test_api_endpoints.py::TestHealthEndpoints::test_get_health_has_valid_timestamp \
  tests/integration/test_api_endpoints.py::TestErrorHandling::test_error_response_structure \
  tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_empty_text \
  tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_invalid_language \
  tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_short_description \
  -v
```

### Step 3: Run all tests

```bash
python3 -m pytest tests/ -v
```

**Expected Output:**
```
===== 121 passed in 0.5s =====
```

### Step 4: Check for warnings

```bash
python3 -m pytest tests/ -v --tb=short 2>&1 | grep -i "deprecation"
```

Should show **0 deprecation warnings** after fixes.

---

## 📊 Progress Tracking

### Before Fixes
```
FAILED tests/integration/test_api_endpoints.py::TestHealthEndpoints::test_get_health_has_valid_timestamp
FAILED tests/integration/test_api_endpoints.py::TestErrorHandling::test_error_response_structure
FAILED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_empty_text
FAILED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_invalid_language
FAILED tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis::test_voice_design_with_short_description

====== 116 passed, 5 failed in 0.51s ======
```

### After Fixes
```
====== 121 passed in 0.5s ======
```

---

## 🚨 Troubleshooting

### If you get "ModuleNotFoundError: No module named 'pydantic_settings'"

```bash
pip3 install pydantic-settings
```

### If you get "ImportError: cannot import name 'field_validator'"

Make sure pydantic is updated:
```bash
pip3 install --upgrade pydantic
```

### If tests still fail after changes

1. Verify all 6 schema classes have been updated
2. Verify all @validator → @field_validator conversions are complete
3. Check that ConfigDict imports work: `from pydantic import ConfigDict`
4. Verify main.py changes are syntactically correct

---

## 📝 Files to Modify

| File | Lines | Changes | Effort |
|------|-------|---------|--------|
| src/api/schemas.py | 1-200 | Migrate validators + add ConfigDict | 20min |
| src/main.py | 80-110 | Update error handler + add helper function | 15min |
| src/config.py | 5 | Already fixed ✅ | 0min |

---

## 🔗 Related Documentation

- **Complete Fix Details:** `.ralph/specs/bug_fixes.md`
- **Implementation Plan:** `.ralph/fix_plan.md`
- **Pydantic V2 Guide:** https://docs.pydantic.dev/latest/

---

## ✨ After Fixes Complete

Once all 5 tests pass:

1. Commit changes:
```bash
git add src/
git commit -m "fix: resolve pydantic v2 compatibility and json serialization issues

- Migrate @validator to @field_validator in schemas.py
- Add ConfigDict to all schema classes
- Fix JSON serialization in error handler
- Map validation errors to specific error codes
- All 121 tests now passing"
```

2. Update documentation:
```bash
# Mark bug fixes as complete in fix_plan.md
# Update README status to 100% complete
```

3. Ready for deployment! 🚀

---

## 📞 Questions?

Refer to `.ralph/specs/bug_fixes.md` for detailed explanations of each issue and fix.
