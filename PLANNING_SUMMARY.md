# Qwen3-TTS API Server - Planning Summary

## Project Goal

Create a production-ready REST API server that exposes all Qwen3-TTS text-to-speech models and features as HTTP endpoints. The API will support voice design, custom voices with presets, voice cloning, and multilingual synthesis.

**Key Requirement:** API must return WAV file paths for all generated audio.

---

## What Has Been Done (Planning Phase)

### ✅ Ralph Framework Setup
- Initialized Ralph project structure
- Created `.ralph/` directory with all required files
- Set up hierarchical documentation system

### ✅ Comprehensive API Specification
**File: `.ralph/specs/api_design.md`** (11 KB, 650+ lines)

Defines:
- **3 Synthesis Endpoints** (Voice Design, Custom Voice, Voice Clone)
- **6 Management Endpoints** (health, models, speakers, voice clone workflows, audio management)
- **Request/Response Schemas** with concrete JSON examples
- **Error Handling** with 14 specific error codes
- **Parameter Validation Rules** for all inputs
- **Configuration Management** (model paths, GPU settings, timeouts)
- **Real-world Usage Examples** for all features

### ✅ Detailed Test Specifications
**File: `.ralph/specs/test_specifications.md`** (13 KB, 800+ lines)

Defines:
- **Unit Tests** (5 test suites covering input validation, language codes, voice descriptions, parameters)
- **Integration Tests** (10 comprehensive endpoint tests)
- **Performance Tests** (5 performance benchmarks with latency & throughput targets)
- **Edge Case Tests** (7 edge case scenarios with expected behaviors)
- **Load Testing** (3 stress/load test scenarios)
- **Test Data Fixtures** (sample audio, text, speaker configurations)
- **Acceptance Criteria** (10 success metrics)

### ✅ Complete Model Integration Guide
**File: `.ralph/specs/model_integration.md`** (12 KB, 700+ lines)

Documents:
- **5 Qwen3-TTS Models** with specifications:
  - Voice Design (1.7B) - Custom voice creation
  - Custom Voice Large (1.7B) - Preset speakers
  - Custom Voice Small (0.6B) - Lightweight version
  - Voice Clone Large (1.7B) - Speaker cloning
  - Voice Clone Small (0.6B) - Lightweight cloning
  - Tokenizer (utility) - Audio encoding/decoding
- **10 Supported Languages** (Chinese, English, Japanese, Korean, German, French, Russian, Portuguese, Spanish, Italian)
- **Model Loading Strategies** (Lazy vs. Eager loading)
- **GPU Memory Management** (3.4GB per large model, unload timeouts)
- **Voice Cloning Workflow** (3-step process: Upload → Create Prompt → Synthesize)
- **Performance Benchmarks** (latency, throughput, memory footprint)
- **9 Preset Speakers** (Alex, Emma, Chen, Maria, Yuki, Min-jun, Klaus, Sophie, Giovanni)

### ✅ Build & Environment Instructions
**File: `.ralph/AGENT.md`** (Updated)

Includes:
- Python dependencies (FastAPI, Torch, Qwen-TTS, etc.)
- Virtual environment setup
- Directory structure (15+ source directories)
- Test execution commands
- Development server startup
- Docker deployment options

### ✅ Detailed Implementation Plan
**File: `.ralph/fix_plan.md`** (Updated)

Organized as:
- **High Priority**: API architecture (3 tasks) + Feature planning (4 tasks)
- **Medium Priority**: Voice cloning, voice design, custom voice, multilingual
- **Testing Phase**: API tests + Model functionality tests
- **Documentation Phase**: API docs + Deployment guide
- **Total: 12+ Planning tasks** clearly defined

---

## Architecture Overview

### API Structure
```
FastAPI Server (Port 8000)
├── Health & Status
│   ├── GET /health
│   └── GET /models
├── Voice Design (Natural Language Voice Creation)
│   └── POST /synthesis/voice_design
├── Custom Voice (Preset Speakers)
│   ├── GET /speakers
│   └── POST /synthesis/custom_voice
├── Voice Cloning (Speaker Cloning)
│   ├── POST /voice_clone/upload_reference
│   ├── POST /voice_clone/create_prompt
│   └── POST /synthesis/voice_clone
└── Audio Management
    ├── GET /audio/{audio_id}
    ├── DELETE /audio/{audio_id}
    └── GET /audio/list
```

### Models Management
```
Model Manager
├── Lazy Loading (on-demand)
├── GPU Memory Management (unload timeout 30 min)
├── Device Selection (CUDA/CPU fallback)
├── Model Weights Directory (./models/weights/)
└── Voice Clone Caching (persistent embeddings)
```

### Data Flow
```
User Request
  ↓
Input Validation (text, language, parameters)
  ↓
Model Selection & Loading (if needed)
  ↓
Qwen3-TTS Synthesis (torch/GPU inference)
  ↓
WAV File Generation & Storage
  ↓
Return: File Path + Metadata
```

---

## Key Features Documented

### 1. Voice Design
- **Input**: Natural language voice description (50-500 chars)
- **Output**: Custom voice synthesizing input text
- **Example**: "Young female voice, British accent, enthusiastic, clear pronunciation"
- **Supported**: All 10 languages

### 2. Custom Voice (Presets)
- **Input**: Preset speaker ID + instruction (optional)
- **Output**: Speech synthesized with chosen speaker
- **Available**: 9 premium pre-designed speakers
- **Control**: Emotion (neutral, happy, sad, angry, calm, excited), speed, instruction

### 3. Voice Cloning
- **Step 1**: Upload 3-5 second reference audio
- **Step 2**: Create reusable voice clone ID from embedding
- **Step 3**: Synthesize text with cloned voice (many times with same ID)
- **Quality**: 95%+ similarity for good reference audio

### 4. Multilingual Support
- **10 Languages**: All supported by all models
- **Language Parameter**: Required in all synthesis requests
- **Sample Text Provided**: For each language in test fixtures

---

## Test Coverage Plan

### By Category
| Category | Coverage | Test Count |
|----------|----------|-----------|
| Input Validation | >90% | 10+ tests |
| API Endpoints | 100% | 10+ tests |
| Model Integration | >80% | 8+ tests |
| Performance | 100% | 5+ tests |
| Edge Cases | >85% | 7+ tests |
| Load Testing | Custom | 3+ scenarios |

### Execution Commands
```bash
pytest tests/unit/ -v                              # Unit tests
pytest tests/integration/ -v                       # Integration tests
pytest tests/ --cov=src --cov-report=html         # All with coverage
locust -f tests/load/locustfile.py --headless     # Load testing
```

---

## Documentation Structure

### Reference Documentation
1. **API Design** (`.ralph/specs/api_design.md`)
   - Complete endpoint specifications
   - Request/response examples
   - Error handling strategies
   - Configuration options

2. **Test Specifications** (`.ralph/specs/test_specifications.md`)
   - Test cases with concrete examples
   - Expected behaviors and assertions
   - Edge cases and error scenarios
   - Performance benchmarks

3. **Model Integration** (`.ralph/specs/model_integration.md`)
   - Model specifications and capabilities
   - Memory requirements and performance
   - Loading strategies and GPU management
   - Voice cloning detailed workflow

### Implementation Guides
1. **AGENT.md** - Build, test, and deployment instructions
2. **fix_plan.md** - Prioritized task list for implementation
3. **PROMPT.md** - Ralph development instructions

---

## Implementation Readiness

### Prerequisites (Before Implementation)
✅ Download Qwen3-TTS model weights (instructions in specs)
✅ Set up Python 3.9+ environment
✅ Understand FastAPI framework
✅ Prepare test fixtures (sample audio, text data)

### NOT Yet Implemented
❌ No source code files created
❌ No actual synthesis logic
❌ No API endpoints
❌ No tests written (only specifications)

### Next Steps (For Implementation Phase)
1. Create FastAPI application structure (src/main.py)
2. Implement input validation (unit tests first)
3. Create model manager and wrappers
4. Implement API endpoints
5. Write integration tests
6. Performance benchmarking
7. Docker containerization

---

## Quality Metrics & Standards

### Test Requirements
- Minimum 85% code coverage
- All tests must pass
- Unit + Integration + Performance tests required
- Real test assertions (not just coverage metrics)

### Performance Targets
- Synthesis latency: <2000ms (custom_voice_large)
- Model load time: <30s (one-time only)
- Throughput: 1.5+ requests/sec per model
- GPU memory: <20GB for 5 concurrent requests

### Documentation Standards
- API: Full endpoint reference with examples
- Tests: Concrete test cases with expected outcomes
- Models: Complete feature matrix and specifications
- Deployment: Docker and environment setup

---

## File Summary

| File | Size | Purpose |
|------|------|---------|
| `.ralph/specs/api_design.md` | 11KB | Complete REST API specification |
| `.ralph/specs/test_specifications.md` | 13KB | Comprehensive test plan |
| `.ralph/specs/model_integration.md` | 12KB | Model integration guide |
| `.ralph/fix_plan.md` | Updated | Task list for implementation |
| `.ralph/AGENT.md` | Updated | Build & deployment instructions |
| `.ralph/PROMPT.md` | Updated | Ralph development context |

**Total Planning Documentation: ~50KB of detailed specifications**

---

## How to Use These Documents

### For Developers Starting Implementation
1. Read `.ralph/specs/api_design.md` for complete API specification
2. Review `.ralph/specs/test_specifications.md` for test cases
3. Check `.ralph/specs/model_integration.md` for model details
4. Follow `.ralph/AGENT.md` for setup and testing
5. Track progress in `.ralph/fix_plan.md`

### For Ralph (Autonomous Implementation)
1. Start with high-priority tasks in `fix_plan.md`
2. Reference specifications in `specs/` directory for detailed requirements
3. Implement tests alongside features (TDD approach)
4. Update `fix_plan.md` after each milestone
5. All implementations must match specification examples

### For Code Review & QA
1. Use API endpoint examples from `api_design.md` for testing
2. Run test cases from `test_specifications.md` as acceptance criteria
3. Verify model behavior against `model_integration.md` specifications
4. Check performance targets in both `model_integration.md` and `test_specifications.md`

---

## Summary

✅ **Complete planning and specification phase for Qwen3-TTS API Server**

All aspects of the API have been thoroughly documented:
- ✅ API design with 9 endpoints
- ✅ All 5 models with specifications
- ✅ 10 languages support documented
- ✅ Voice cloning 3-step workflow defined
- ✅ 30+ test cases specified with examples
- ✅ Performance benchmarks defined
- ✅ Deployment instructions provided
- ✅ Error handling strategy detailed
- ✅ Configuration management documented

**Ready for implementation phase when approved.**

Created with Ralph framework for organized, autonomous development.
