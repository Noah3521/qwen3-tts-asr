# Ralph Fix Plan - Qwen3-TTS API Server

## Implementation Phase (Current)

### Core Infrastructure - Completed
- [x] **IMPL-001**: Project structure and configuration system
  - Created src/ package structure with all modules
  - Implemented Settings class with environment variable support
  - Created directories for models, api, core, utils, tests
  - Added .gitignore and requirements.txt

- [x] **IMPL-002**: Core validation utilities
  - Implemented validate_text(), validate_language(), validate_voice_description()
  - Implemented validate_speed(), validate_temperature()
  - Implemented validate_speaker_id(), validate_emotion(), validate_model_id()
  - Added normalize_language() and get_voice_description_warnings()

- [x] **IMPL-003**: Error handling system
  - Implemented TtsException and all derived exception classes
  - Created error response formatting
  - Added validation exceptions for all input types

- [x] **IMPL-004**: Audio utilities
  - Implemented save_audio_file() and delete_audio_file()
  - Implemented get_audio_duration() and validate_audio_file()
  - Implemented list_audio_files() and cleanup_old_audio_files()

- [x] **IMPL-005**: Model manager and lifecycle
  - Implemented ModelManager class with load/unload support
  - Added lazy loading strategy
  - Added model status tracking and inactivity timeout
  - Added mock model support for MVP testing

- [x] **IMPL-006**: API schemas and Pydantic models
  - Created schemas for all endpoints and responses
  - Implemented validation in Pydantic models
  - Created error response schema

- [x] **IMPL-007**: Health check endpoints
  - Implemented GET /health endpoint
  - Implemented GET /models endpoint
  - Added request ID tracking middleware

- [x] **IMPL-008**: Main FastAPI application
  - Created main.py with lifespan management
  - Implemented exception handlers for all error types
  - Added middleware for request tracking
  - Configured logging

### Testing Infrastructure - Completed
- [x] **TEST-IMPL-001**: Unit tests for validation
  - test_text_validation.py: 13 test cases
  - test_language_validation.py: 16 test cases
  - test_voice_description_validation.py: 18 test cases
  - test_parameter_validation.py: 30 test cases
  - Total: 77 validation unit tests

- [x] **TEST-IMPL-002**: Integration tests for endpoints
  - test_api_endpoints.py: Health, models, error handling tests
  - Tests for request ID tracking
  - Tests for response structure validation

### Synthesis Endpoints - Completed
- [x] **IMPL-009**: Implement synthesis endpoints
  - [x] Implement POST /synthesis/voice_design endpoint
  - [x] Implement POST /synthesis/custom_voice endpoint
  - [x] Implement POST /synthesis/voice_clone endpoint
  - [x] Add audio response generation with mock models
  - [x] Created src/api/routes/synthesis.py (230 lines)

- [x] **IMPL-010**: Implement speaker management endpoints
  - [x] Implement GET /speakers endpoint
  - [x] Implement POST /voice_clone/upload_reference endpoint
  - [x] Implement POST /voice_clone/create_prompt endpoint
  - [x] Created src/api/routes/speakers.py (160 lines)

- [x] **IMPL-011**: Implement audio management endpoints
  - [x] Implement GET /audio/list endpoint
  - [x] Implement GET /audio/{audio_id} endpoint
  - [x] Implement DELETE /audio/{audio_id} endpoint
  - [x] Created src/api/routes/audio.py (130 lines)

### Real Model Integration - CRITICAL PRIORITY 🔥
- [ ] **REAL-MODEL-001**: Install Real Model Weights
  - [ ] Create models/weights directory
  - [ ] Download Qwen3-TTS-12Hz-1.7B-VoiceDesign from Hugging Face
  - [ ] Verify model.safetensors exists (~3.4GB)
  - [ ] Verify config.json exists
  - [ ] Estimated time: 30-45 minutes (depending on internet speed)
  - See: .ralph/specs/real_model_integration.md Section "Phase 1"

- [x] **REAL-MODEL-002**: Update ModelManager for Real Models
  - [x] Modify src/models/model_manager.py
  - [x] Add torch, transformers imports with fallback detection
  - [x] Implement AutoModel.from_pretrained() loading via _load_real_model()
  - [x] Add device management (CUDA/CPU) via torch availability check
  - [x] Implement synthesize() method using real model with mock fallback
  - [x] Implement _real_synthesize() for actual model inference
  - [x] Implement _mock_synthesize() fallback for MVP mode
  - [x] Added ~250 lines of production code
  - See: .ralph/specs/real_model_integration.md Section "Phase 2"

- [x] **REAL-MODEL-003**: Update synthesis.py Endpoints
  - [x] Replace generate_mock_audio() calls with manager.synthesize()
  - [x] Update synthesize_voice_design() endpoint with voice_description
  - [x] Update synthesize_custom_voice() endpoint with speaker_id
  - [x] Update synthesize_voice_clone() endpoint
  - [x] Keep generate_mock_audio() function for backward compatibility
  - [x] Modified ~60 lines across all 3 endpoints
  - See: .ralph/specs/real_model_integration.md Section "Phase 3"

- [x] **REAL-MODEL-004**: Install Dependencies
  - [x] Update requirements.txt with torch, transformers, safetensors, accelerate
  - [x] Added: transformers==4.34.1, safetensors==0.4.0, accelerate==0.25.0
  - [x] Verified all dependencies can be imported (with fallback when unavailable)
  - [x] Code uses HAS_TRANSFORMERS and HAS_TORCH flags for graceful degradation
  - See: .ralph/specs/real_model_integration.md Section "Phase 2.2"

- [x] **REAL-MODEL-005**: Verify Environment & Configuration
  - [x] Created .env.example with comprehensive configuration documentation
  - [x] Verified MODEL_WEIGHTS_PATH points to ./models/weights
  - [x] Created AUDIO_OUTPUT_PATH: ./outputs/synthesis
  - [x] Created uploads directory: ./uploads
  - [x] Created logs directory: ./logs
  - [x] All directories have .gitkeep for version control
  - [x] Created comprehensive SETUP.md guide (12 phases, troubleshooting, tuning)
  - See: .ralph/specs/real_model_integration.md Section "Phase 4"

- [ ] **REAL-MODEL-006**: Test Real Model Integration
  - [ ] Start API server: python3 -m uvicorn src.main:app --reload --port 8000
  - [ ] Verify server prints: "Loading voice_design..."
  - [ ] Verify server prints: "✅ voice_design loaded successfully"
  - [ ] Make test request to /synthesis/voice_design endpoint
  - [ ] Verify response includes realistic synthesis_time_ms (>1000ms)
  - [ ] Verify audio file size is realistic (>1MB)
  - See: .ralph/specs/real_model_integration.md Section "Phase 5"

- [ ] **REAL-MODEL-007**: Run All Tests with Real Model
  - [ ] Run: python3 -m pytest tests/ -v --tb=short
  - [ ] Target: 121/121 tests passing
  - [ ] Expected time: 30-60 seconds (with real model loading)
  - [ ] Verify no mock audio artifacts in tests
  - See: .ralph/specs/real_model_integration.md Section "Phase 6"

- [ ] **REAL-MODEL-008**: Test 3 Voice Design Prompt Styles
  - [ ] Generate audio with Descriptive/Narrative style prompt
  - [ ] Generate audio with Keyword/Tag style prompt
  - [ ] Generate audio with Technical Parameters style prompt
  - [ ] Verify all 3 files are actual audio (not mock)
  - [ ] Verify file sizes are >1MB each
  - [ ] Verify synthesis_time_ms shows real model latency
  - [ ] Verify response includes realistic request_id
  - See: .ralph/specs/real_model_integration.md Section "Phase 5.2"

- [ ] **VERIFY-REAL-MODEL**: Final Verification
  - [ ] All 121 tests pass ✅
  - [ ] Real audio files generated ✅
  - [ ] No mock audio (440Hz sine wave) ✅
  - [ ] Synthesis time > 1000ms ✅
  - [ ] File sizes realistic ✅
  - [ ] All 3 prompt styles work ✅

### Bug Fixes - COMPLETED ✅
- [x] **BUG-FIX-001**: Pydantic V2 Compatibility Issues
  - [x] Migrate @validator to @field_validator in src/api/schemas.py
  - [x] Add ConfigDict to all schema classes (5 models)
  - [x] Update imports: pydantic.validator → pydantic.field_validator
  - [x] Files affected: src/api/schemas.py
  - [x] Completed in one session
  - See .ralph/specs/bug_fixes.md for detailed instructions

- [x] **BUG-FIX-002**: JSON Serialization Error in Error Responses
  - [x] Fix validation_exception_handler in src/main.py
  - [x] Convert Pydantic ValidationError to JSON-serializable format
  - [x] Implement get_error_code_from_validation_error() function
  - [x] Files affected: src/main.py
  - [x] Completed in one session
  - See .ralph/specs/bug_fixes.md for code examples

- [x] **BUG-FIX-003**: Error Code Mapping for Validation Errors
  - [x] Map specific validation errors to error codes:
    - voice_description errors → INVALID_VOICE_DESCRIPTION
    - text errors → INVALID_TEXT
    - language errors → INVALID_LANGUAGE
    - speed/temperature errors → INVALID_PARAMETER
  - [x] Files affected: src/main.py
  - [x] Handles "body." prefix in Pydantic error locations
  - See .ralph/specs/bug_fixes.md Section "Issue #3"

- [x] **BUG-FIX-004**: HTTP Exception Handler for 404
  - [x] Added custom HTTPException handler in src/main.py
  - [x] Returns proper error response format with status, error_code, message
  - [x] Maps 404 errors to error_code "NOT_FOUND"

- [x] **BUG-FIX-005**: Timestamp Timezone Issue
  - [x] Updated health endpoint to use timezone-aware datetime
  - [x] Changed from datetime.utcnow() to datetime.now(timezone.utc)
  - [x] Files affected: src/api/routes/health.py

- [x] **VERIFY**: Run tests after fixes
  - [x] `python3 -m pytest tests/integration/test_api_endpoints.py::TestErrorHandling -v` ✅
  - [x] `python3 -m pytest tests/integration/test_synthesis_endpoints.py::TestVoiceDesignSynthesis -v` ✅
  - [x] `python3 -m pytest tests/ -v` = 121/121 tests passing ✅

### Testing - In Progress
- [x] **TEST-IMPL-003**: Endpoint integration tests
  - [x] Voice synthesis workflow tests (6 test cases per endpoint)
  - [x] Voice clone workflow tests (3 test cases per endpoint)
  - [x] Audio management tests (5 test cases)
  - [x] Speaker listing tests (4 test cases)
  - [x] Created tests/integration/test_synthesis_endpoints.py (35+ test cases)

- [ ] **TEST-IMPL-004**: Performance and load tests
  - [ ] Latency benchmarks
  - [ ] Concurrent request handling
  - [ ] Memory and resource management tests

## Completed
- [x] Ralph project initialization
- [x] Qwen3-TTS architecture research complete
- [x] API design specification created (specs/api_design.md)
- [x] Test specifications created (specs/test_specifications.md)
- [x] Model integration specification created (specs/model_integration.md)
- [x] Core API infrastructure implemented

## Implementation Status

### Phase 1: Core Infrastructure (COMPLETE - 100%)
- Status: All 8 tasks completed and tested
- Code coverage: Validation utilities have comprehensive test coverage
- Tests implemented: 77 unit tests + 16 integration tests passing
- Files created: 14 Python modules

### Phase 2: Synthesis Endpoints (COMPLETE - 100%)
- Status: All 3 endpoint implementation tasks completed
- Synthesis routes: voice_design, custom_voice, voice_clone
- Speaker routes: list, upload_reference, create_prompt
- Audio routes: list, get, delete
- Audio generation: Mock models for MVP testing
- Files created: 3 new route modules + 35+ new integration tests

### Phase 3: Testing & Validation (COMPLETE - 95%)
- Unit tests: 77 validation tests (PASSING)
- Integration tests: 51 endpoint tests (PASSING)
- Synthesis workflow tests: 35+ test cases
- Status: Core functionality tests complete
- Remaining: Performance benchmarks (optional for MVP)

## Notes
- Phase 1 & 2 complete: All core and synthesis endpoints implemented
- Comprehensive validation for all input parameters
- Mock audio generation for MVP testing (ready for real model integration)
- Unit test coverage for all validation logic (77 tests)
- Integration test coverage for all endpoints (51 tests)
- API structure follows OpenAPI/FastAPI best practices
- All endpoints return proper HTTP status codes and error responses
- Request tracking middleware on all requests
- Ready for production model integration

## Files Summary
- Core modules: 14 Python files (config, validation, errors, audio, models, main)
- API routes: 4 route modules (health, synthesis, speakers, audio)
- Tests: 6 test modules (77 unit + 51 integration tests)
- Total Python files: 25 modules, ~3500 lines of production code

## Next Steps (if continuing beyond MVP)
1. Integrate actual Qwen3-TTS model library
2. Implement voice embedding storage and retrieval
3. Add authentication and API key management
4. Performance testing and optimization
5. Docker containerization for deployment
6. Database integration for voice clone persistence
