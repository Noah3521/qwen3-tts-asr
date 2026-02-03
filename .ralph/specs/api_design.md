# Qwen3-TTS API Design Specification

## 1. Overview

The Qwen3-TTS API Server exposes a production-ready REST API that provides access to all Qwen3-TTS models and features. The API supports multiple voice synthesis modes and returns WAV file paths for generated audio.

**API Server Architecture:**
- Framework: FastAPI (async HTTP server)
- Language: Python 3.9+
- Base URL: `http://localhost:8000` (configurable)
- Response Format: JSON
- Audio Output: WAV files (saved to disk, path returned in response)

---

## 2. Core Resources & Models

### 2.1 Available TTS Models

The API supports 5 core Qwen3-TTS models:

| Model ID | Name | Base Size | Key Feature | Use Case |
|----------|------|-----------|------------|----------|
| `voice_design` | Qwen3-TTS-12Hz-1.7B-VoiceDesign | 1.7B | Create voices from natural language descriptions | Design custom voices dynamically |
| `custom_voice_large` | Qwen3-TTS-12Hz-1.7B-CustomVoice | 1.7B | 9 premium pre-designed voices + instruction control | Production voice synthesis with presets |
| `custom_voice_small` | Qwen3-TTS-12Hz-0.6B-CustomVoice | 0.6B | Lightweight CustomVoice | Low-resource environments |
| `voice_clone_large` | Qwen3-TTS-12Hz-1.7B-Base | 1.7B | 3-second voice cloning | Speaker cloning from reference audio |
| `voice_clone_small` | Qwen3-TTS-12Hz-0.6B-Base | 0.6B | Lightweight cloning model | Low-resource voice cloning |
| `tokenizer` | Qwen3-TTS-Tokenizer-12Hz | - | Encode/decode audio independently | Audio preprocessing/postprocessing |

### 2.2 Supported Languages

All models support these 10 languages:
1. Chinese (zh)
2. English (en)
3. Japanese (ja)
4. Korean (ko)
5. German (de)
6. French (fr)
7. Russian (ru)
8. Portuguese (pt)
9. Spanish (es)
10. Italian (it)

### 2.3 Audio Specifications

**Output Format:**
- Format: WAV (PCM)
- Sample Rate: 24,000 Hz (24kHz)
- Channels: 1 (Mono)
- Bit Depth: 16-bit PCM
- Duration: Variable (based on input text)

**Performance Targets:**
- Low-latency streaming: 97ms synthesis latency
- Real-time factor: <0.5x (synthesis faster than playback)

---

## 3. API Endpoints

### 3.1 Health & Status Endpoints

#### GET /health
**Purpose:** Check API server status

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "2024-02-04T10:30:00Z",
  "version": "1.0.0"
}
```

#### GET /models
**Purpose:** List available models and their status

**Response (200 OK):**
```json
{
  "models": [
    {
      "id": "voice_design",
      "name": "Qwen3-TTS-12Hz-1.7B-VoiceDesign",
      "size_gb": 3.4,
      "loaded": true,
      "languages": ["zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"],
      "features": ["voice_design"]
    },
    {
      "id": "custom_voice_large",
      "name": "Qwen3-TTS-12Hz-1.7B-CustomVoice",
      "size_gb": 3.4,
      "loaded": true,
      "languages": ["zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"],
      "features": ["custom_voice", "instruction_control"],
      "available_speakers": 9
    },
    {
      "id": "voice_clone_large",
      "name": "Qwen3-TTS-12Hz-1.7B-Base",
      "size_gb": 3.4,
      "loaded": true,
      "languages": ["zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"],
      "features": ["voice_clone"],
      "max_reference_duration_seconds": 3
    }
  ]
}
```

---

### 3.2 Voice Design Endpoints

#### POST /synthesis/voice_design
**Purpose:** Generate speech using natural language voice descriptions

**Request:**
```json
{
  "text": "你好，欢迎使用我们的语音服务。",
  "language": "zh",
  "voice_description": "A warm, friendly female voice with a slight accent, speaking at normal speed with clear pronunciation",
  "speed": 1.0,
  "temperature": 0.7,
  "model_id": "voice_design"
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/voice_design_20240204_103001_abc123.wav",
  "duration_seconds": 4.2,
  "sample_rate_hz": 24000,
  "synthesis_time_ms": 1850,
  "request_id": "req_abc123"
}
```

**Error Response (400 Bad Request):**
```json
{
  "status": "error",
  "error_code": "INVALID_VOICE_DESCRIPTION",
  "message": "Voice description is too vague. Please include: gender, age range, accent, speaking style, and emotional tone.",
  "request_id": "req_abc123"
}
```

**Parameters:**
- `text` (required): Text to synthesize (max 1000 characters)
- `language` (required): Language code (zh, en, ja, ko, de, fr, ru, pt, es, it)
- `voice_description` (required): Natural language description of desired voice (min 20 characters)
- `speed` (optional): Speed multiplier (0.5-2.0, default 1.0)
- `temperature` (optional): Voice variation (0.1-1.0, default 0.7)
- `model_id` (optional): Specific model to use (default: voice_design)

---

### 3.3 Custom Voice Endpoints

#### POST /synthesis/custom_voice
**Purpose:** Generate speech using preset speakers

**Request:**
```json
{
  "text": "Hello, this is a test message.",
  "language": "en",
  "speaker_id": "speaker_001",
  "speaker_instruction": "Speak with enthusiasm and energy",
  "speed": 1.0,
  "emotion": "neutral",
  "model_id": "custom_voice_large"
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/custom_voice_20240204_103015_def456.wav",
  "duration_seconds": 2.8,
  "sample_rate_hz": 24000,
  "speaker_used": "speaker_001",
  "synthesis_time_ms": 1200,
  "request_id": "req_def456"
}
```

**GET /speakers**
**Purpose:** List available speaker presets

**Response (200 OK):**
```json
{
  "speakers": [
    {
      "speaker_id": "speaker_001",
      "name": "Alex",
      "gender": "male",
      "age_approximate": "30-40",
      "accent": "neutral",
      "sample_audio_path": "/samples/speaker_001.wav"
    },
    {
      "speaker_id": "speaker_002",
      "name": "Emma",
      "gender": "female",
      "age_approximate": "25-35",
      "accent": "british",
      "sample_audio_path": "/samples/speaker_002.wav"
    },
    {
      "speaker_id": "speaker_003",
      "name": "Chen",
      "gender": "male",
      "age_approximate": "35-45",
      "accent": "mandarin",
      "sample_audio_path": "/samples/speaker_003.wav"
    }
  ]
}
```

**Parameters for POST /synthesis/custom_voice:**
- `text` (required): Text to synthesize (max 1000 characters)
- `language` (required): Language code
- `speaker_id` (required): Preset speaker ID (from /speakers)
- `speaker_instruction` (optional): Natural language instructions for voice control
- `speed` (optional): Speed multiplier (0.5-2.0, default 1.0)
- `emotion` (optional): Emotional tone (neutral, happy, sad, angry, calm, excited)
- `model_id` (optional): Model to use (default: custom_voice_large)

---

### 3.4 Voice Cloning Endpoints

#### POST /voice_clone/create_prompt
**Purpose:** Create a reusable speaker embedding from reference audio

**Request:**
```json
{
  "reference_audio_path": "/uploads/reference_voice.wav",
  "speaker_name": "John Doe",
  "language": "en",
  "model_id": "voice_clone_large"
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "voice_clone_id": "clone_xyz789",
  "speaker_name": "John Doe",
  "reference_duration_seconds": 2.8,
  "created_at": "2024-02-04T10:30:00Z",
  "message": "Voice clone created successfully. Use clone_id in synthesis requests."
}
```

#### POST /synthesis/voice_clone
**Purpose:** Generate speech using a cloned voice

**Request:**
```json
{
  "text": "I can now speak in my own voice!",
  "language": "en",
  "voice_clone_id": "clone_xyz789",
  "speed": 1.0,
  "emotion": "neutral",
  "model_id": "voice_clone_large"
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/voice_clone_20240204_103030_ghi789.wav",
  "duration_seconds": 3.2,
  "sample_rate_hz": 24000,
  "voice_clone_id": "clone_xyz789",
  "synthesis_time_ms": 1500,
  "request_id": "req_ghi789"
}
```

#### POST /voice_clone/upload_reference
**Purpose:** Upload reference audio file for voice cloning

**Request (multipart/form-data):**
```
POST /voice_clone/upload_reference
Content-Type: multipart/form-data

file: <WAV file, 3-5 seconds duration>
speaker_name: "Jane Smith"
language: "en"
model_id: "voice_clone_large"
```

**Response (200 OK):**
```json
{
  "status": "success",
  "upload_id": "upload_abc123",
  "file_path": "/uploads/reference_voices/jane_smith_abc123.wav",
  "duration_seconds": 4.2,
  "message": "Use this file path in /voice_clone/create_prompt"
}
```

**Parameters:**
- `text` (required): Text to synthesize
- `language` (required): Language code
- `voice_clone_id` (required): Voice clone ID from /voice_clone/create_prompt
- `speed` (optional): Speed multiplier (0.5-2.0, default 1.0)
- `emotion` (optional): Emotional tone
- `model_id` (optional): Model to use (default: voice_clone_large)

---

### 3.5 Audio Management Endpoints

#### GET /audio/{audio_id}
**Purpose:** Download generated audio file

**Response (200 OK):**
- Content-Type: audio/wav
- Binary WAV file data

#### DELETE /audio/{audio_id}
**Purpose:** Delete generated audio file

**Response (200 OK):**
```json
{
  "status": "success",
  "message": "Audio file deleted successfully"
}
```

#### GET /audio/list
**Purpose:** List all generated audio files with metadata

**Response (200 OK):**
```json
{
  "total_files": 42,
  "total_size_mb": 120.5,
  "files": [
    {
      "audio_id": "abc123",
      "filename": "voice_design_20240204_103001_abc123.wav",
      "path": "/outputs/synthesis/voice_design_20240204_103001_abc123.wav",
      "size_bytes": 184320,
      "duration_seconds": 4.2,
      "created_at": "2024-02-04T10:30:01Z",
      "synthesis_type": "voice_design",
      "speaker_id": null,
      "clone_id": null
    }
  ]
}
```

---

## 4. Error Handling

### 4.1 Standard Error Response

All error responses follow this format:

```json
{
  "status": "error",
  "error_code": "ERROR_CODE",
  "message": "Human-readable error message",
  "details": {
    "field": "specific details about the error"
  },
  "request_id": "req_unique_id"
}
```

### 4.2 Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| INVALID_TEXT | 400 | Text is empty or exceeds max length |
| INVALID_LANGUAGE | 400 | Language code not supported |
| INVALID_VOICE_DESCRIPTION | 400 | Voice description is invalid or unclear |
| INVALID_SPEAKER_ID | 400 | Speaker ID not found |
| INVALID_VOICE_CLONE_ID | 400 | Voice clone ID not found |
| MODEL_NOT_LOADED | 503 | Requested model is not loaded |
| MODEL_NOT_FOUND | 404 | Model ID doesn't exist |
| INVALID_AUDIO_FILE | 400 | Uploaded audio file is invalid |
| SYNTHESIS_FAILED | 500 | TTS synthesis failed |
| FILE_WRITE_ERROR | 500 | Failed to save audio file |
| FILE_NOT_FOUND | 404 | Audio file not found |
| INVALID_REQUEST | 400 | Malformed JSON request |
| RATE_LIMITED | 429 | Too many requests |
| INTERNAL_ERROR | 500 | Internal server error |

---

## 5. API Request/Response Validation

### 5.1 Request Validation Rules

**Text Field:**
- Minimum: 1 character
- Maximum: 1000 characters
- No null bytes
- Supports unicode

**Language Field:**
- Must be one of: zh, en, ja, ko, de, fr, ru, pt, es, it
- Case-insensitive (zh, ZH, Zh all accepted, normalized to lowercase)

**Voice Description:**
- Minimum: 20 characters
- Maximum: 500 characters
- Should include: gender, age range, accent, speaking style, emotion

**Speed Parameter:**
- Range: 0.5 to 2.0
- Default: 1.0
- Increment: 0.1

**Temperature Parameter:**
- Range: 0.1 to 1.0
- Default: 0.7
- Controls voice variation/stability

---

## 6. Concurrency & Performance

### 6.1 Request Handling

- **Max concurrent requests:** 10 (configurable)
- **Request timeout:** 60 seconds
- **Queue strategy:** FIFO with priority for voice_clone_create_prompt

### 6.2 Model Loading

- **Lazy loading:** Models loaded on first use
- **GPU memory management:** Unload models if not used for 30 minutes
- **Model weight path:** `/models/weights/` (configurable)

---

## 7. Configuration

### 7.1 Server Configuration

```yaml
server:
  host: "0.0.0.0"
  port: 8000
  workers: 4
  timeout_seconds: 60
  max_concurrent_requests: 10

models:
  weights_directory: "./models/weights"
  device: "cuda"  # or "cpu"
  unload_timeout_minutes: 30
  auto_load_on_startup: ["custom_voice_large"]

audio:
  output_directory: "./outputs/synthesis"
  upload_directory: "./uploads"
  max_file_size_mb: 10
  cleanup_days: 30

logging:
  level: "INFO"
  file: "./logs/api.log"
```

---

## 8. Examples by Use Case

### 8.1 Simple Text-to-Speech (Custom Voice)

```bash
curl -X POST http://localhost:8000/synthesis/custom_voice \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello world",
    "language": "en",
    "speaker_id": "speaker_001"
  }'
```

### 8.2 Create Custom Voice (Voice Design)

```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello world",
    "language": "en",
    "voice_description": "A young, cheerful female voice with a slight American accent"
  }'
```

### 8.3 Clone Your Own Voice

```bash
# Step 1: Upload reference audio
curl -X POST http://localhost:8000/voice_clone/upload_reference \
  -F "file=@my_voice.wav" \
  -F "speaker_name=MyVoice" \
  -F "language=en"

# Step 2: Create voice clone (from response upload_id or file_path)
curl -X POST http://localhost:8000/voice_clone/create_prompt \
  -H "Content-Type: application/json" \
  -d '{
    "reference_audio_path": "/uploads/reference_voices/my_voice_abc123.wav",
    "speaker_name": "MyVoice",
    "language": "en"
  }'

# Step 3: Generate speech with cloned voice
curl -X POST http://localhost:8000/synthesis/voice_clone \
  -H "Content-Type: application/json" \
  -d '{
    "text": "This is me speaking",
    "language": "en",
    "voice_clone_id": "clone_xyz789"
  }'
```

---

## 9. Future Enhancement Endpoints (Not in MVP)

These endpoints are documented for future expansion but NOT required in initial implementation:

- `POST /batch/synthesis` - Batch synthesis requests
- `POST /synthesis/stream` - Server-sent events for streaming synthesis
- `GET /synthesis/{request_id}/status` - Check synthesis status for long-running requests
- `DELETE /voice_clone/{clone_id}` - Delete voice clone
- `PATCH /voice_clone/{clone_id}` - Update voice clone settings

---

## 10. Security Considerations

1. **Input Validation:** All inputs must be validated before processing
2. **File Storage:** Generated audio files should be stored outside web root
3. **Access Control:** Consider adding API keys for production (not in MVP)
4. **Resource Limits:** Enforce file size, text length, and rate limits
5. **Logging:** Log all synthesis requests with timestamps and parameters
6. **Cleanup:** Implement automatic cleanup of old audio files (configurable retention)

---

## 11. Deployment Assumptions

- Model weights downloaded and stored locally
- GPU available (CUDA 11.8+) or fallback to CPU
- Sufficient disk space for audio outputs (recommend 50GB+)
- Python 3.9+ runtime
- FastAPI, torch, torchaudio, qwen-tts libraries
