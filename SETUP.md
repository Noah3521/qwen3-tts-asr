# Qwen3-TTS API Server - Setup Guide

This guide walks through setting up the Qwen3-TTS API Server for both MVP (mock audio) and production (real models) use.

## Prerequisites

- Python 3.9 or higher
- pip package manager
- 8GB+ RAM (16GB+ recommended for GPU inference)
- NVIDIA GPU (optional, but recommended for production)

## Quick Start (MVP Mode - Mock Audio)

The API server works out-of-the-box with mock audio generation (440Hz sine wave) for testing:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the API server
python3 -m uvicorn src.main:app --reload --port 8000

# 3. Test the API
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is a test",
    "language": "en",
    "voice_description": "A warm, friendly male voice with clear pronunciation"
  }'

# 4. Access API documentation
# Open browser: http://localhost:8000/docs
```

## Production Setup (Real Qwen3-TTS Models)

To use real Qwen3-TTS models instead of mock audio:

### Phase 1: Download Model Weights

```bash
# Create weights directory
mkdir -p models/weights

# Download model from Hugging Face
# You need: Qwen3-TTS-12Hz-1.7B-VoiceDesign (~3.4GB)
#
# Option A: Using git-lfs (recommended)
cd models/weights
git clone https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
cd ../..

# Option B: Manual download (see Hugging Face documentation)
```

**Verify installation:**
```bash
ls models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign/
# Should show: model.safetensors, config.json, and other model files
```

### Phase 2: Install Real Model Dependencies

The base requirements.txt already includes PyTorch, but you may need additional optimization:

```bash
# Install all dependencies
pip install -r requirements.txt

# For GPU acceleration (if using NVIDIA GPU)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Verify PyTorch installation
python3 -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA Available: {torch.cuda.is_available()}')"
```

### Phase 3: Environment Configuration

Create a `.env` file based on `.env.example`:

```bash
# Copy example configuration
cp .env.example .env

# Edit for your environment
nano .env
```

**Key configuration options:**

```ini
# GPU or CPU inference
MODEL_DEVICE=cuda        # Use "cuda" for GPU, "cpu" for CPU-only
MODEL_DTYPE=float16      # Use float16 on GPU, float32 on CPU

# Model path must point to downloaded weights
MODEL_WEIGHTS_PATH=./models/weights

# Output directories
AUDIO_OUTPUT_PATH=./outputs/synthesis
AUDIO_UPLOAD_PATH=./uploads
```

**Choosing device and dtype:**

| Scenario | MODEL_DEVICE | MODEL_DTYPE | Notes |
|----------|--------------|-------------|-------|
| NVIDIA GPU (8GB+ VRAM) | cuda | float16 | Fastest, lowest memory |
| NVIDIA GPU (4-8GB VRAM) | cuda | float32 | Slower, medium memory |
| CPU only | cpu | float32 | Slowest, high memory |
| AMD/Intel GPU | cpu | float32 | Fallback option |

### Phase 4: GPU Setup (if using NVIDIA)

```bash
# Verify CUDA installation
nvidia-smi

# If CUDA not found, install:
# - Download from: https://developer.nvidia.com/cuda-downloads
# - Or use package manager: sudo apt install nvidia-cuda-toolkit

# Set GPU device (optional, for multi-GPU systems)
export CUDA_VISIBLE_DEVICES=0  # Use first GPU
```

### Phase 5: Start API Server

```bash
# Start with real models
python3 -m uvicorn src.main:app --reload --port 8000

# Server output should show:
# INFO:     Uvicorn running on http://0.0.0.0:8000
# INFO:     Application startup complete
# INFO:     Loading voice_design...
# INFO:     ✅ voice_design loaded successfully
```

### Phase 6: Verify Real Model Integration

```bash
# Test voice design synthesis with real model
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is a test with the real Qwen3-TTS model",
    "language": "en",
    "voice_description": "A warm, friendly female voice with clear English pronunciation"
  }'

# Expected response:
# - synthesis_time_ms should be > 1000ms (real model latency)
# - audio file should be large (> 1MB for realistic speech)
# - Audio file should NOT be a 440Hz sine wave
```

### Phase 7: Run Tests

```bash
# Run full test suite with real models
python3 -m pytest tests/ -v

# Run specific tests
python3 -m pytest tests/integration/test_synthesis_endpoints.py -v
python3 -m pytest tests/unit/test_validation.py -v

# Run with coverage
python3 -m pytest tests/ --cov=src --cov-report=html
```

## Testing Synthesis Quality

To verify real model output quality:

```python
import requests
import json
from pathlib import Path

# Test different voice descriptions
descriptions = [
    # Descriptive/Narrative style
    "A warm, friendly female voice with a British accent, clear pronunciation, speaking at normal speed",

    # Keyword/Tag style
    "female, warm, British, clear, calm, natural",

    # Technical Parameters style
    "Voice characteristics: female, age 30-40, accent British RP, tempo normal, emotion calm"
]

for i, description in enumerate(descriptions):
    response = requests.post(
        "http://localhost:8000/synthesis/voice_design",
        json={
            "text": "Hello world, this is a test of the Qwen3-TTS model.",
            "language": "en",
            "voice_description": description
        }
    )

    data = response.json()
    print(f"Style {i+1}: {description[:50]}...")
    print(f"  Duration: {data['duration_seconds']:.2f}s")
    print(f"  Synthesis time: {data['synthesis_time_ms']:.0f}ms")
    print(f"  Audio path: {data['audio_path']}")
```

## Performance Tuning

### GPU Memory Optimization

```python
# In environment or code:
torch.cuda.empty_cache()  # Clear GPU cache
torch.cuda.set_per_process_memory_fraction(0.5)  # Limit GPU memory to 50%
```

### CPU-based Inference

```bash
# Force CPU-only inference even with GPU available
export CUDA_VISIBLE_DEVICES=""

# Or set in .env:
MODEL_DEVICE=cpu
```

### Model Caching

The ModelManager automatically caches loaded models. Configure cache behavior:

```python
# In .env:
MODEL_UNLOAD_TIMEOUT_MINUTES=30  # Keep unused models for 30 minutes
```

## Troubleshooting

### Issue: CUDA out of memory

**Solution:**
```bash
# Reduce batch size or use float32
MODEL_DTYPE=float32

# Or reduce memory usage
python3 -c "import torch; torch.cuda.set_per_process_memory_fraction(0.8)"
```

### Issue: Model fails to load

**Solution:**
```bash
# Verify model weights exist
ls -la models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign/

# Check permissions
chmod -R 755 models/weights/

# Try CPU inference
MODEL_DEVICE=cpu
```

### Issue: Slow synthesis (>30s for short text)

**Solution:**
```bash
# Enable GPU acceleration if available
MODEL_DEVICE=cuda
MODEL_DTYPE=float16

# Or reduce text length
# Max 1000 characters per request
```

### Issue: Audio quality issues

**Solution:**
```bash
# Try different voice descriptions
# Verify model is real (not mock):
# - Check synthesis_time_ms > 1000ms
# - Check audio file size > 1MB
# - Verify not 440Hz sine wave in output

# Check logs for warnings
tail -f logs/api.log
```

## API Documentation

Once running, interactive API documentation is available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Project Structure

```
qwen3-tts-api/
├── src/                          # Source code
│   ├── main.py                   # FastAPI application
│   ├── config.py                 # Configuration management
│   ├── models/
│   │   └── model_manager.py       # Real/mock model management
│   ├── api/
│   │   ├── routes/
│   │   │   ├── health.py          # Health check endpoints
│   │   │   ├── synthesis.py        # Synthesis endpoints
│   │   │   ├── speakers.py         # Speaker management
│   │   │   └── audio.py            # Audio management
│   │   └── schemas.py             # Pydantic models
│   └── core/
│       ├── validation.py          # Input validation
│       ├── errors.py              # Custom exceptions
│       └── audio.py               # Audio utilities
├── models/
│   └── weights/                  # Model weights directory
├── outputs/
│   └── synthesis/                # Generated audio files
├── logs/                         # Application logs
├── tests/                        # Test suites
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment template
└── .env                         # Environment config (create from example)
```

## Next Steps

1. ✅ Install dependencies
2. ✅ Download model weights (if using production)
3. ✅ Configure environment (.env)
4. ✅ Start API server
5. ✅ Verify synthesis quality
6. ✅ Run test suite
7. Deploy to production (Docker, cloud, etc.)

## Support

For issues or questions:
1. Check logs: `tail -f logs/api.log`
2. Review Qwen3-TTS documentation: https://github.com/QwenLM/Qwen3-TTS
3. Check API docs: http://localhost:8000/docs

## License

See LICENSE file for details.
