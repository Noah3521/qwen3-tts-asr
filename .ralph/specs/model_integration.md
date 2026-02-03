# Qwen3-TTS Model Integration Specification

## 1. Overview

This document specifies how all 5 Qwen3-TTS models will be integrated into the API server. Each model has specific capabilities, resource requirements, and API interfaces.

---

## 2. Model Specifications

### 2.1 Qwen3-TTS-12Hz-1.7B-VoiceDesign

**Model ID:** `voice_design`

**Purpose:** Generate speech with voices created from natural language descriptions

**Technical Details:**
- Base size: 1.7B parameters
- Architecture: Discrete multi-codebook language model
- Tokenizer: Qwen3-TTS-Tokenizer-12Hz
- Estimated memory: 3.4GB on GPU (float16)
- Inference speed: ~1000-3000ms for 50-char text

**Capabilities:**
- Voice creation from textual descriptions (gender, age, accent, emotion, style)
- Natural language voice instruction understanding
- 10 language support (with accent/regional variations)
- Emotional control through description parsing

**API Integration:**
```
Endpoint: POST /synthesis/voice_design
Method: generate_voice_design() from qwen-tts library
Parameters:
  - text: str
  - language: str (zh, en, ja, ko, de, fr, ru, pt, es, it)
  - voice_description: str (natural language description)
  - speed: float (0.5-2.0)
  - temperature: float (0.1-1.0)
Returns:
  - audio: np.ndarray (audio samples)
  - sample_rate: int (24000)
```

**Voice Description Attributes Mapping:**
```
Attribute             | Examples                              | API Parameter
Gender                | male/female/neutral                   | Parsed from description
Age Range             | young/middle-aged/elderly             | Parsed from description
Accent/Regional       | american/british/indian/mandarin      | Parsed from description
Speaking Style        | formal/casual/friendly/professional   | Parsed from description
Emotional Tone        | happy/sad/angry/calm/excited         | Parsed from description
Speech Rate          | slow/normal/fast                      | speed parameter (0.5-2.0)
Voice Warmth         | cold/neutral/warm                     | temperature parameter (0.1-1.0)
```

**Example Voice Descriptions:**
- "A warm, friendly female voice, British accent, middle-aged, speaking calmly and professionally"
- "Young male voice, American accent, enthusiastic and energetic, speaking at a normal pace"
- "Elderly female voice, Mandarin accent, wise and patient, clear pronunciation"

**Known Limitations:**
- Voice description must be descriptive enough (minimum 20 characters, recommended 50+)
- Voice consistency across multiple synthesis calls depends on description detail
- Performance varies with description complexity

---

### 2.2 Qwen3-TTS-12Hz-1.7B-CustomVoice

**Model ID:** `custom_voice_large`

**Purpose:** Generate speech with preset voices and instruction-based control

**Technical Details:**
- Base size: 1.7B parameters
- Architecture: Discrete multi-codebook LM with preset speaker embeddings
- Tokenizer: Qwen3-TTS-Tokenizer-12Hz
- Estimated memory: 3.4GB on GPU (float16)
- Inference speed: ~800-2000ms for 50-char text (fastest model)
- Available speakers: 9 pre-designed voices

**Capabilities:**
- Synthesis with 9 premium preset speakers
- Natural language instructions for voice control (emotion, prosody, timbre)
- Adaptive voice characteristics based on text semantics
- Low-latency synthesis (97ms target)
- Supports all 10 languages with each speaker

**API Integration:**
```
Endpoint: POST /synthesis/custom_voice
Method: generate_custom_voice() from qwen-tts library
Parameters:
  - text: str
  - language: str
  - speaker_id: str (speaker_001 to speaker_009)
  - speaker_instruction: str (optional, natural language instructions)
  - speed: float (0.5-2.0)
  - emotion: str (neutral, happy, sad, angry, calm, excited)
Returns:
  - audio: np.ndarray (audio samples)
  - sample_rate: int (24000)
```

**Available Speakers (9 presets):**
```
Speaker ID    | Name      | Gender | Age Range    | Accent/Tone
speaker_001   | Alex      | Male   | 30-40        | Neutral (Standard American English)
speaker_002   | Emma      | Female | 25-35        | British English
speaker_003   | Chen      | Male   | 35-45        | Mandarin Chinese
speaker_004   | Maria     | Female | 28-38        | Spanish/Portuguese
speaker_005   | Yuki      | Female | 20-30        | Japanese
speaker_006   | Min-jun   | Male   | 25-35        | Korean
speaker_007   | Klaus     | Male   | 40-50        | German
speaker_008   | Sophie    | Female | 30-40        | French
speaker_009   | Giovanni  | Male   | 35-45        | Italian
```

**Instruction Control Examples:**
- "Speak with enthusiasm and energy, slightly faster pace"
- "Use a calm, reassuring tone, speak slowly for clarity"
- "Add more emotion and expression, like telling a story"
- "Professional news anchor style, clear and authoritative"

**Emotion Parameter Behavior:**
| Emotion | Effect |
|---------|--------|
| neutral | Standard, natural speaking voice |
| happy | Elevated pitch, faster pace, bright tone |
| sad | Lower pitch, slower pace, somber tone |
| angry | Aggressive tone, clipped speech, intense |
| calm | Relaxed pace, warm tone, soothing |
| excited | High energy, varying pitch, enthusiastic |

**Language & Speaker Combinations:**
- All 9 speakers support all 10 languages
- Speaker characteristics (tone, accent) remain consistent across languages
- Language detection from text input is automatic if ambiguous

---

### 2.3 Qwen3-TTS-12Hz-0.6B-CustomVoice

**Model ID:** `custom_voice_small`

**Purpose:** Lightweight version of CustomVoice for resource-constrained environments

**Technical Details:**
- Base size: 0.6B parameters (40% smaller than large version)
- Memory footprint: ~1.2GB on GPU (float16)
- Inference speed: ~600-1500ms for 50-char text
- Available speakers: Same 9 preset speakers (with slightly reduced voice variation)
- Quality: 85-90% of large model quality

**Capabilities:**
- Same as CustomVoice large, but optimized for resource efficiency
- Suitable for edge devices or high-throughput scenarios
- Acceptable quality for most use cases (real-time chat, notifications)

**API Integration:**
```
Same endpoints as custom_voice_large
Model selection: model_id: "custom_voice_small"
All parameters identical
```

**Performance Trade-offs:**
- Voice variation slightly reduced
- Instruction control less nuanced but still functional
- Faster synthesis enables higher throughput
- Recommended when: GPU memory <8GB, high concurrency needed, real-time requirement

---

### 2.4 Qwen3-TTS-12Hz-1.7B-Base (Voice Clone - Large)

**Model ID:** `voice_clone_large`

**Purpose:** Clone speaker characteristics from 3-5 second reference audio

**Technical Details:**
- Base size: 1.7B parameters
- Memory footprint: 3.4GB on GPU (float16)
- Reference audio duration: 3-5 seconds (optimal), 1-10 seconds (acceptable)
- Speaker embedding: Fixed-size speaker representation
- Inference speed: ~1000-2500ms for 50-char text

**Capabilities:**
- Extract speaker embedding from reference audio
- Synthesize text in cloned voice with high fidelity
- Voice characteristics preserved across multiple synthesis calls
- Same speaker embedding reusable for different texts and languages
- Supports emotional instruction control on cloned voice

**Voice Cloning Workflow:**

```
Step 1: Upload Reference Audio
  Endpoint: POST /voice_clone/upload_reference
  Input: WAV audio file (3-5 seconds recommended)
  Output: upload_id, file_path

Step 2: Create Speaker Embedding/Prompt
  Endpoint: POST /voice_clone/create_prompt
  Input: file_path, speaker_name, language
  Processing: Extract speaker embedding from audio
  Output: voice_clone_id (persistent identifier)

Step 3: Synthesis with Cloned Voice
  Endpoint: POST /synthesis/voice_clone
  Input: text, voice_clone_id, language, emotion, speed
  Output: audio_path, synthesis_time
  Reuse: Same voice_clone_id for multiple synthesis calls
```

**API Integration:**
```
Method 1: generate_voice_clone() - direct synthesis
  Parameters:
    - text: str
    - language: str
    - reference_audio: np.ndarray or path
    - speed: float (0.5-2.0)
    - emotion: str
  Returns: audio

Method 2: create_voice_clone_prompt() - create reusable embedding
  Parameters:
    - reference_audio: np.ndarray or path
    - speaker_name: str
    - language: str
  Returns: speaker_prompt (embedding tensor)

Method 3: generate_custom_voice with speaker_prompt
  Parameters:
    - text: str
    - speaker_prompt: tensor (from Step 2)
    - language: str
    - speed: float
    - emotion: str
  Returns: audio
```

**Reference Audio Requirements:**
```
Format:        WAV (PCM) or MP3
Sample Rate:   16kHz, 22.05kHz, or 24kHz (auto-converted)
Channels:      Mono or Stereo (stereo averaged to mono)
Duration:      1-10 seconds (3-5 seconds optimal)
Quality:       Minimum 8-bit PCM, 16-bit recommended
Language:      Specified during prompt creation
Speaker:       Single speaker (multiple speakers will degrade quality)
```

**Quality Expectations:**
- 3-5 seconds reference: Excellent voice fidelity (95%+ similarity)
- 1-3 seconds reference: Good fidelity (85-95% similarity) with some variability
- 5-10 seconds reference: Excellent fidelity, may capture speaker style variations

**Reusability & Storage:**
- Voice clone embeddings are stored in memory and database
- Embeddings are ~5-10 MB each (depending on implementation)
- Embeddings can be persisted to disk for later loading
- No need to re-create prompt if voice_clone_id is saved

---

### 2.5 Qwen3-TTS-12Hz-0.6B-Base (Voice Clone - Small)

**Model ID:** `voice_clone_small`

**Purpose:** Lightweight voice cloning for resource-constrained scenarios

**Technical Details:**
- Base size: 0.6B parameters
- Memory footprint: ~1.2GB on GPU (float16)
- Reference audio duration: Same as large (1-10 seconds)
- Inference speed: ~700-1800ms for 50-char text
- Quality: 85-90% of large model

**Capabilities:**
- Same voice cloning workflow as large model
- Optimized for efficiency without major quality loss
- Suitable for edge devices or high-throughput scenarios

**API Integration:**
```
Same as voice_clone_large
Model selection: model_id: "voice_clone_small"
```

---

### 2.6 Qwen3-TTS-Tokenizer-12Hz

**Model ID:** `tokenizer`

**Purpose:** Encode/decode audio independently for preprocessing and postprocessing

**Technical Details:**
- Purpose: Audio tokenization (discrete codebook representation)
- Used by: All 5 models internally
- Encoding: Convert continuous audio waveform to discrete tokens
- Decoding: Convert discrete tokens back to audio waveform
- Token vocabulary: 4096 tokens (12Hz, 12 codebooks)

**API Integration (Optional Exposure):**
```
Endpoint: POST /tokenizer/encode
Input: audio WAV file
Output: token sequence (JSON array)
Use case: Advanced users, custom audio preprocessing

Endpoint: POST /tokenizer/decode
Input: token sequence (JSON array)
Output: audio WAV file
Use case: Advanced users, audio manipulation, artifact removal
```

**Not Required in MVP** but useful for advanced features:
- Audio enhancement/manipulation
- Token-level audio analysis
- Custom voice characteristics blending

---

## 3. Model Loading & Management

### 3.1 Initialization Strategy

**Lazy Loading (Recommended):**
```
- Models NOT loaded on server startup
- Models loaded on first request for that model
- Subsequent requests reuse loaded model
- Reduces startup time and memory footprint
- Initial request slower (~30 seconds for model load)
```

**Eager Loading (Alternative):**
```
- Load specified models on server startup
- Configuration: auto_load_on_startup: ["custom_voice_large"]
- Trade-off: Slower startup, faster first request
- Useful for high-availability deployments
```

### 3.2 Model Weight Storage

**Directory Structure:**
```
models/
├── weights/
│   ├── Qwen3-TTS-12Hz-1.7B-VoiceDesign/
│   │   ├── model.safetensors
│   │   ├── config.json
│   │   └── README.md
│   ├── Qwen3-TTS-12Hz-1.7B-CustomVoice/
│   ├── Qwen3-TTS-12Hz-0.6B-CustomVoice/
│   ├── Qwen3-TTS-12Hz-1.7B-Base/
│   ├── Qwen3-TTS-12Hz-0.6B-Base/
│   └── Qwen3-TTS-Tokenizer-12Hz/
├── cache/
│   ├── voice_clones/
│   │   ├── clone_xyz789.pt  # Stored embeddings
│   │   └── clone_metadata.json
│   └── synthesis_cache/
└── config.yaml
```

**Download/Installation:**
```bash
# Manual download (as per Qwen3-TTS docs)
git clone https://huggingface.co/Alibaba-NLP/Qwen3-TTS-12Hz-1.7B-VoiceDesign
cd Qwen3-TTS-12Hz-1.7B-VoiceDesign
wget https://[huggingface-url]/model.safetensors
# Repeat for all 5 models
```

### 3.3 GPU Memory Management

**Single Model Loading:**
```
Model              | Memory (float16) | Memory (float32)
voice_design       | 3.4GB           | 6.8GB
custom_voice_large | 3.4GB           | 6.8GB
custom_voice_small | 1.2GB           | 2.4GB
voice_clone_large  | 3.4GB           | 6.8GB
voice_clone_small  | 1.2GB           | 2.4GB
tokenizer          | <500MB          | <1GB
```

**GPU Memory Scenario:**
```
Scenario: 24GB GPU, float16 inference
- Load custom_voice_large: 3.4GB
- Load voice_design: 3.4GB
- Load voice_clone_large: 3.4GB
- Load tokenizer: 0.5GB
- Computation headroom: 13.3GB
- Total: Can load 3 large models + tokenizer comfortably

Scenario: 8GB GPU
- Load custom_voice_small: 1.2GB
- Load voice_clone_small: 1.2GB
- Computation headroom: 5.6GB
- Cannot load large models together
- Solution: Unload models not in use (unload_timeout_minutes: 30)
```

**Unloading Strategy:**
```python
# Pseudo-code for model lifecycle
class ModelManager:
    def load_model(model_id):
        if model_id not in memory:
            load_weights_from_disk(model_id)
            set_unload_timer(model_id, timeout=30min)
        return model

    def unload_model(model_id):
        if model_id in memory:
            del memory[model_id]  # Garbage collection
            torch.cuda.empty_cache()

    def _on_unload_timeout(model_id):
        unload_model(model_id)
        log(f"Unloaded {model_id} due to inactivity")
```

### 3.4 Model Configuration

**Configuration File (.ralph/specs/model_config.yaml):**
```yaml
models:
  voice_design:
    id: "voice_design"
    model_name: "Qwen3-TTS-12Hz-1.7B-VoiceDesign"
    path: "models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign"
    size_gb: 3.4
    parameters_b: 1.7
    languages: [zh, en, ja, ko, de, fr, ru, pt, es, it]
    features: [voice_design]
    inference_type: "torch"
    device_preference: "cuda"
    fallback_device: "cpu"

  custom_voice_large:
    id: "custom_voice_large"
    model_name: "Qwen3-TTS-12Hz-1.7B-CustomVoice"
    path: "models/weights/Qwen3-TTS-12Hz-1.7B-CustomVoice"
    size_gb: 3.4
    parameters_b: 1.7
    languages: [zh, en, ja, ko, de, fr, ru, pt, es, it]
    features: [custom_voice, instruction_control]
    available_speakers: 9
    inference_type: "torch"
    device_preference: "cuda"
    fallback_device: "cpu"

  # ... rest of models ...

# Global model settings
model_management:
  auto_load_on_startup: []  # Empty for lazy loading
  unload_timeout_minutes: 30
  max_models_in_memory: 3
  device: "cuda"  # or "cpu"
  dtype: "float16"  # or "float32"

tokenizer:
  model_name: "Qwen3-TTS-Tokenizer-12Hz"
  path: "models/weights/Qwen3-TTS-Tokenizer-12Hz"
  vocabulary_size: 4096
  codebooks: 12
  sample_rate: 24000
```

---

## 4. Model Feature Matrix

### 4.1 Features by Model

| Feature | VoiceDesign | CustomVoiceLarge | CustomVoiceSmall | VoiceCloneLarge | VoiceCloneSmall |
|---------|------------|-----------------|-----------------|-----------------|-----------------|
| Voice from description | ✅ | ❌ | ❌ | ❌ | ❌ |
| Preset speakers | ❌ | ✅ (9) | ✅ (9) | ❌ | ❌ |
| Instruction control | ✅ (description) | ✅ | ✅ | ✅ | ✅ |
| Voice cloning | ❌ | ❌ | ❌ | ✅ | ✅ |
| Emotion control | ✅ | ✅ | ✅ | ✅ | ✅ |
| Speed control | ✅ | ✅ | ✅ | ✅ | ✅ |
| All 10 languages | ✅ | ✅ | ✅ | ✅ | ✅ |
| Low latency (<2s) | ❌ | ✅ | ✅ | ❌ | ❌ |
| Memory efficient | ❌ | ❌ | ✅ | ❌ | ✅ |
| Voice consistency | Medium | High | High | Very High | Very High |

### 4.2 Use Case Recommendations

| Use Case | Recommended Model | Reason |
|----------|-------------------|--------|
| Real-time chatbot | custom_voice_small | Low latency, memory efficient |
| Premium voice synthesis | custom_voice_large | High quality, preset speakers |
| Custom voice design | voice_design | Create unique voices from descriptions |
| Personal voice cloning | voice_clone_large | Excellent fidelity, reusable |
| Edge device deployment | custom_voice_small or voice_clone_small | Limited resources |
| Voice customization | voice_design or custom_voice with instructions | Maximum flexibility |
| Batch processing | custom_voice_large or voice_design | Quality over speed |

---

## 5. Model Integration Testing

### 5.1 Basic Model Loading Test

```
Test: Load each model independently
1. Initialize ModelManager
2. Call load_model("voice_design")
   - Model loads successfully
   - GPU memory increases by ~3.4GB
   - Model accessible for inference
3. Call synthesize() with loaded model
   - Output is valid audio
   - Sample rate is 24000 Hz
4. Call unload_model("voice_design")
   - Model removed from memory
   - GPU memory freed
```

### 5.2 Model Compatibility Test

```
Test: Verify each model's supported parameters
1. voice_design model:
   - Accepts: text, language, voice_description, speed, temperature
   - Rejects: speaker_id, voice_clone_id

2. custom_voice models:
   - Accepts: text, language, speaker_id, speaker_instruction, emotion, speed
   - Rejects: voice_description, voice_clone_id

3. voice_clone models:
   - Accepts: text, language, voice_clone_id, emotion, speed
   - Accepts create_voice_clone_prompt(reference_audio, language)
   - Rejects: speaker_id, voice_description
```

### 5.3 Cross-Language Model Test

```
Test: Synthesize sample text in all 10 languages
Languages: [zh, en, ja, ko, de, fr, ru, pt, es, it]
For each language:
  1. Load custom_voice_large
  2. Synthesize 50-character sample text
  3. Verify output audio is valid WAV
  4. Check sample rate is 24000 Hz
  5. Verify duration is reasonable (2-5 seconds for 50 chars)
```

---

## 6. Model Upgrade & Versioning

### 6.1 Version Tracking

```
models/weights/Qwen3-TTS-12Hz-1.7B-CustomVoice/
├── v1.0/  (current stable)
│   ├── model.safetensors
│   ├── config.json
│   └── metadata.json
└── v1.1/  (new version)
    ├── model.safetensors
    ├── config.json
    └── metadata.json
```

**Metadata JSON:**
```json
{
  "model_name": "Qwen3-TTS-12Hz-1.7B-CustomVoice",
  "version": "1.0",
  "release_date": "2024-01-15",
  "quality_improvements": ["Better prosody", "Reduced artifacts"],
  "breaking_changes": false,
  "compatible_languages": 10,
  "available_speakers": 9
}
```

### 6.2 Rollback Strategy

- Keep previous version in models/weights/
- Configuration specifies which version to use
- Can switch versions by changing model path
- No downtime required for version switch

---

## 7. Known Issues & Workarounds

### Issue 1: Model Load Time
- **Problem**: First synthesis takes 20-30 seconds due to model loading
- **Solution**: Implement server health check that pre-loads critical models
- **Workaround**: Document in API docs, allow clients to expect longer first request

### Issue 2: GPU Memory Fragmentation
- **Problem**: After many synthesis, GPU memory becomes fragmented
- **Solution**: Periodic model reload or GPU memory compaction
- **Workaround**: Implement hourly server restart if memory usage exceeds threshold

### Issue 3: Voice Clone Embedding Storage
- **Problem**: Where to persist voice clone embeddings?
- **Solution**: Store as `.pt` files in models/cache/voice_clones/
- **Backup**: Also store in database with voice_clone_id, name, language, created_at

### Issue 4: Reference Audio Quality Variability
- **Problem**: Poor quality reference audio produces poor clones
- **Solution**: Add reference audio validation (silence detection, noise estimation)
- **Documentation**: Provide clear guidelines on recording reference audio

---

## 8. Implementation Checklist

### Model Manager Implementation
- [ ] Create ModelManager class
- [ ] Implement lazy loading
- [ ] Implement GPU memory management
- [ ] Implement model unload timeout
- [ ] Add model loading status tracking
- [ ] Add error handling for missing weights

### Model API Wrappers
- [ ] Wrap voice_design() API
- [ ] Wrap custom_voice() API
- [ ] Wrap voice_clone() API
- [ ] Wrap create_voice_clone_prompt() API
- [ ] Add parameter validation for each
- [ ] Add return value normalization

### Configuration & Loading
- [ ] Create model configuration file
- [ ] Create model download documentation
- [ ] Implement configuration file parser
- [ ] Add model weight validation (checksum)
- [ ] Add device selection (GPU/CPU) logic

### Testing Integration
- [ ] Create model loading tests
- [ ] Create cross-language tests
- [ ] Create memory management tests
- [ ] Create performance benchmark tests
- [ ] Create error handling tests

---

## 9. Performance Benchmarks (Expected)

All tests on NVIDIA A100 GPU with float16 inference:

| Model | Latency (50 chars) | Throughput | Memory |
|-------|-------------------|-----------|--------|
| voice_design | 1500-2500ms | 1.4 req/sec | 3.4GB |
| custom_voice_large | 800-1500ms | 1.8 req/sec | 3.4GB |
| custom_voice_small | 600-1200ms | 2.2 req/sec | 1.2GB |
| voice_clone_large | 1000-2000ms | 1.5 req/sec | 3.4GB |
| voice_clone_small | 700-1400ms | 1.9 req/sec | 1.2GB |

Note: Latencies include model loading time for first request. Subsequent requests are 20-30% faster.
