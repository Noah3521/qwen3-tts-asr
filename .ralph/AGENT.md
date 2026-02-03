# Qwen3-TTS API Server - Agent Build Instructions

## Project Overview

**Project**: Qwen3-TTS API Server
**Purpose**: Production-ready REST API exposing all Qwen3-TTS models and features
**Language**: Python 3.9+
**Framework**: FastAPI
**Status**: Planning & Specification Phase (NOT YET IMPLEMENTED)

## Project Setup

```bash
# Create Python virtual environment
python3.9 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install core dependencies
pip install fastapi==0.104.1
pip install uvicorn==0.24.0
pip install torch==2.0.1
pip install torchaudio==2.0.2
pip install pydantic==2.4.2
pip install python-multipart==0.0.6
pip install librosa==0.10.0
pip install numpy==1.24.3

# Install Qwen3-TTS library
pip install qwen-tts==0.1.0

# Install development dependencies
pip install pytest==7.4.3
pip install pytest-asyncio==0.21.1
pip install pytest-httpx==0.25.1
pip install pytest-cov==4.1.0
pip install locust==2.16.1

# Create requirements.txt for reproducibility
pip freeze > requirements.txt
```

## Environment Setup

```bash
# Create output directories
mkdir -p outputs/synthesis
mkdir -p outputs/audio
mkdir -p uploads/reference_voices
mkdir -p models/weights
mkdir -p logs

# Download model weights (instructions in /ralph/specs/model_integration.md)
# Example:
# git clone https://huggingface.co/Alibaba-NLP/Qwen3-TTS-12Hz-1.7B-CustomVoice
# mv Qwen3-TTS-12Hz-1.7B-CustomVoice models/weights/

# Create .env file for configuration
cat > .env << 'EOF'
MODEL_WEIGHTS_PATH=./models/weights
AUDIO_OUTPUT_PATH=./outputs/synthesis
UPLOAD_PATH=./uploads
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
DEVICE=cuda  # or cpu
MAX_CONCURRENT_REQUESTS=10
EOF
```

## Running Tests

```bash
# Run all unit tests
pytest tests/unit/ -v

# Run integration tests (requires models)
pytest tests/integration/ -v

# Run all tests with coverage report
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_text_validation.py -v

# Run performance tests (optional, slow)
pytest tests/performance/ -v -s

# Load testing with Locust
locust -f tests/load/locustfile.py --headless -u 100 -r 10 -t 5m
```

## Development Server

```bash
# Start API server (development mode)
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Start API server (production mode)
uvicorn src.main:app --workers 4 --host 0.0.0.0 --port 8000

# Check API health
curl http://localhost:8000/health

# Check available models
curl http://localhost:8000/models
```

## Build & Deployment

```bash
# Create Docker image
docker build -t qwen3-tts-api:latest .

# Run Docker container
docker run -d \
  --gpus all \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/outputs:/app/outputs \
  qwen3-tts-api:latest

# Build Python package
python -m pip install build
python -m build

# Install from built wheel
pip install dist/qwen3_tts_api-0.1.0-py3-none-any.whl
```

## Directory Structure

```
qwen3-tts-api/
├── src/
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── models/
│   │   ├── __init__.py
│   │   ├── model_manager.py    # Model loading & lifecycle management
│   │   ├── voice_design.py     # Voice design model wrapper
│   │   ├── custom_voice.py     # Custom voice model wrapper
│   │   └── voice_clone.py      # Voice cloning model wrapper
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── health.py       # Health & status endpoints
│   │   │   ├── synthesis.py    # Synthesis endpoints
│   │   │   ├── voice_clone.py  # Voice clone endpoints
│   │   │   ├── speakers.py     # Speaker list endpoints
│   │   │   └── audio.py        # Audio management endpoints
│   │   └── schemas.py          # Pydantic request/response models
│   ├── core/
│   │   ├── validation.py       # Input validation utilities
│   │   ├── audio.py            # Audio processing utilities
│   │   └── errors.py           # Custom exception classes
│   └── utils/
│       ├── logging.py          # Logging configuration
│       └── storage.py          # File storage utilities
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Pytest configuration & fixtures
│   ├── unit/
│   │   ├── test_text_validation.py
│   │   ├── test_language_validation.py
│   │   ├── test_voice_description.py
│   │   ├── test_parameter_validation.py
│   │   └── test_model_manager.py
│   ├── integration/
│   │   ├── test_api_endpoints.py
│   │   ├── test_voice_clone_workflow.py
│   │   ├── test_multilingual.py
│   │   └── test_model_integration.py
│   ├── performance/
│   │   ├── test_latency.py
│   │   ├── test_throughput.py
│   │   └── test_resource_management.py
│   ├── load/
│   │   └── locustfile.py       # Load testing with Locust
│   └── fixtures/
│       ├── sample_texts.json
│       ├── audio/              # Sample audio files for testing
│       └── speakers.json
├── models/
│   ├── weights/                # Downloaded model weights (not in repo)
│   └── config.yaml             # Model configuration
├── outputs/
│   ├── synthesis/              # Generated audio files
│   └── logs/                   # Synthesis logs
├── uploads/                    # Uploaded reference audio
├── .ralph/
│   ├── PROMPT.md              # Ralph development instructions
│   ├── AGENT.md               # This file
│   ├── fix_plan.md            # Task list (updated during implementation)
│   ├── specs/
│   │   ├── api_design.md      # Detailed API specification
│   │   ├── test_specifications.md  # Complete test plan
│   │   ├── model_integration.md    # Model integration details
│   │   └── deployment.md      # Deployment guidelines
│   └── logs/                  # Ralph execution logs
├── Dockerfile                  # Docker image definition
├── docker-compose.yml          # Docker compose for full stack
├── requirements.txt            # Python dependencies
├── .env.example               # Example environment variables
├── .gitignore
├── README.md
└── pyproject.toml             # Python project metadata

Note: models/weights/ directory is NOT in repository (size ~20GB)
All model weights must be downloaded separately per model_integration.md
```

## Key Learnings

### Planning Phase (Current)
- ALL specifications should be detailed and comprehensive
- Test specifications should include concrete examples and edge cases
- Document both happy path and error scenarios
- Consider resource requirements early (GPU memory, disk space)
- Define clear acceptance criteria for each feature

### Implementation Phase (Future)
- Will update this section during implementation
- Document any model loading gotchas
- Track fastest test execution patterns
- Record optimization discoveries
- Note any Qwen3-TTS library quirks or limitations

### Known Challenges (Anticipated)
1. **Model Loading**: First synthesis will be slow (~30s for model load)
   - Solution: Implement async model loading, document expectation
2. **GPU Memory**: Multiple large models require careful management
   - Solution: Implement aggressive unloading, provide small model variants
3. **Voice Quality Consistency**: Voice clones depend on reference audio quality
   - Solution: Add reference audio validation, provide recording guidelines
4. **Multilingual Handling**: Some text may be ambiguous (code-switching)
   - Solution: Add language parameter as required field, document behavior

## Feature Development Quality Standards

**CRITICAL**: All new features MUST meet the following mandatory requirements before being considered complete.

### Testing Requirements

- **Minimum Coverage**: 85% code coverage ratio required for all new code
- **Test Pass Rate**: 100% - all tests must pass, no exceptions
- **Test Types Required**:
  - Unit tests for all business logic and services
  - Integration tests for API endpoints or main functionality
  - End-to-end tests for critical user workflows
- **Coverage Validation**: Run coverage reports before marking features complete:
  ```bash
  # Examples by language/framework
  npm run test:coverage
  pytest --cov=src tests/ --cov-report=term-missing
  cargo tarpaulin --out Html
  ```
- **Test Quality**: Tests must validate behavior, not just achieve coverage metrics
- **Test Documentation**: Complex test scenarios must include comments explaining the test strategy

### Git Workflow Requirements

Before moving to the next feature, ALL changes must be:

1. **Committed with Clear Messages**:
   ```bash
   git add .
   git commit -m "feat(module): descriptive message following conventional commits"
   ```
   - Use conventional commit format: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, etc.
   - Include scope when applicable: `feat(api):`, `fix(ui):`, `test(auth):`
   - Write descriptive messages that explain WHAT changed and WHY

2. **Pushed to Remote Repository**:
   ```bash
   git push origin <branch-name>
   ```
   - Never leave completed features uncommitted
   - Push regularly to maintain backup and enable collaboration
   - Ensure CI/CD pipelines pass before considering feature complete

3. **Branch Hygiene**:
   - Work on feature branches, never directly on `main`
   - Branch naming convention: `feature/<feature-name>`, `fix/<issue-name>`, `docs/<doc-update>`
   - Create pull requests for all significant changes

4. **Ralph Integration**:
   - Update .ralph/fix_plan.md with new tasks before starting work
   - Mark items complete in .ralph/fix_plan.md upon completion
   - Update .ralph/PROMPT.md if development patterns change
   - Test features work within Ralph's autonomous loop

### Documentation Requirements

**ALL implementation documentation MUST remain synchronized with the codebase**:

1. **Code Documentation**:
   - Language-appropriate documentation (JSDoc, docstrings, etc.)
   - Update inline comments when implementation changes
   - Remove outdated comments immediately

2. **Implementation Documentation**:
   - Update relevant sections in this AGENT.md file
   - Keep build and test commands current
   - Update configuration examples when defaults change
   - Document breaking changes prominently

3. **README Updates**:
   - Keep feature lists current
   - Update setup instructions when dependencies change
   - Maintain accurate command examples
   - Update version compatibility information

4. **AGENT.md Maintenance**:
   - Add new build patterns to relevant sections
   - Update "Key Learnings" with new insights
   - Keep command examples accurate and tested
   - Document new testing patterns or quality gates

### Feature Completion Checklist

Before marking ANY feature as complete, verify:

- [ ] All tests pass with appropriate framework command
- [ ] Code coverage meets 85% minimum threshold
- [ ] Coverage report reviewed for meaningful test quality
- [ ] Code formatted according to project standards
- [ ] Type checking passes (if applicable)
- [ ] All changes committed with conventional commit messages
- [ ] All commits pushed to remote repository
- [ ] .ralph/fix_plan.md task marked as complete
- [ ] Implementation documentation updated
- [ ] Inline code comments updated or added
- [ ] .ralph/AGENT.md updated (if new patterns introduced)
- [ ] Breaking changes documented
- [ ] Features tested within Ralph loop (if applicable)
- [ ] CI/CD pipeline passes

### Rationale

These standards ensure:
- **Quality**: High test coverage and pass rates prevent regressions
- **Traceability**: Git commits and .ralph/fix_plan.md provide clear history of changes
- **Maintainability**: Current documentation reduces onboarding time and prevents knowledge loss
- **Collaboration**: Pushed changes enable team visibility and code review
- **Reliability**: Consistent quality gates maintain production stability
- **Automation**: Ralph integration ensures continuous development practices

**Enforcement**: AI agents should automatically apply these standards to all feature development tasks without requiring explicit instruction for each task.
