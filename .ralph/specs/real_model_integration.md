# Real Model Integration - Qwen3-TTS Implementation

## Overview

현재 상태: **Mock 오디오만 생성 중** (440Hz 사인파)
목표: **실제 Qwen3-TTS 모델로 실제 음성 생성**

**Success Criteria:**
- ✅ 실제 모델 가중치 로드
- ✅ 실제 음성 합성 실행
- ✅ 모든 121개 테스트 통과
- ✅ 3가지 프롬프트 스타일 모두 동작

---

## Phase 1: 모델 가중치 설치

### Step 1.1: Hugging Face 모델 다운로드

**필수 모델 (우선순위순):**

```bash
# 1. Voice Design 모델 (메인 테스트용)
mkdir -p models/weights
cd models/weights

# Voice Design 모델 (3.4GB)
git clone https://huggingface.co/Alibaba-NLP/Qwen3-TTS-12Hz-1.7B-VoiceDesign

# Custom Voice 모델 (3.4GB - 선택사항)
git clone https://huggingface.co/Alibaba-NLP/Qwen3-TTS-12Hz-1.7B-CustomVoice

# 모델 가중치 확인
ls -lah Qwen3-TTS-12Hz-1.7B-VoiceDesign/
```

**예상 출력:**
```
drwxr-xr-x  Qwen3-TTS-12Hz-1.7B-VoiceDesign/
  ├── model.safetensors         (3.4GB)
  ├── config.json
  ├── README.md
  └── tokenizer files
```

### Step 1.2: 모델 경로 확인

```bash
# config.py에서 설정한 경로 확인
MODEL_WEIGHTS_PATH="./models/weights"

# 파일 구조 검증
python3 -c "
import os
model_path = './models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
required_files = ['model.safetensors', 'config.json']
for f in required_files:
    path = os.path.join(model_path, f)
    if os.path.exists(path):
        size_gb = os.path.getsize(path) / (1024**3)
        print(f'✅ {f}: {size_gb:.2f}GB')
    else:
        print(f'❌ {f}: NOT FOUND')
"
```

---

## Phase 2: ModelManager 업데이트

### Step 2.1: src/models/model_manager.py 수정

**파일 위치:** `src/models/model_manager.py`

**변경사항:**

```python
# ===== BEFORE (Mock 모델) =====
class ModelManager:
    def load_model(self, model_id: str):
        """Load a model (mock for MVP)."""
        return {"type": "mock", "model_id": model_id}

# ===== AFTER (실제 모델) =====
import torch
from transformers import AutoModel, AutoTokenizer

class ModelManager:
    def __init__(self):
        """Initialize model manager with real model loading."""
        self.models = {}
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.dtype = torch.float16 if self.device.type == "cuda" else torch.float32

    def load_model(self, model_id: str):
        """Load actual Qwen3-TTS model from weights."""

        # 모델이 이미 로드되어 있으면 반환
        if model_id in self.models:
            return self.models[model_id]

        # 모델 경로 매핑
        model_paths = {
            "voice_design": "./models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
            "custom_voice_large": "./models/weights/Qwen3-TTS-12Hz-1.7B-CustomVoice",
            "voice_clone_large": "./models/weights/Qwen3-TTS-12Hz-1.7B-Base",
        }

        model_path = model_paths.get(model_id)
        if not model_path:
            raise ValueError(f"Unknown model: {model_id}")

        # 모델 로드
        print(f"Loading {model_id} from {model_path}...")

        try:
            # 실제 Qwen3-TTS 모델 로드
            model = AutoModel.from_pretrained(
                model_path,
                trust_remote_code=True,
                torch_dtype=self.dtype,
                device_map="auto" if self.device.type == "cuda" else None
            ).eval()

            # 모델 캐시 저장
            self.models[model_id] = {
                "model": model,
                "model_id": model_id,
                "device": self.device,
                "dtype": self.dtype
            }

            print(f"✅ {model_id} loaded successfully on {self.device}")
            return self.models[model_id]

        except Exception as e:
            raise RuntimeError(f"Failed to load model {model_id}: {str(e)}")

    def synthesize(self, model_id: str, text: str, voice_description: str = None,
                   language: str = "en", speed: float = 1.0, **kwargs):
        """Synthesize audio using real model."""

        model_info = self.load_model(model_id)
        model = model_info["model"]

        # Qwen3-TTS API 호출 (실제 구현)
        with torch.no_grad():
            # 텍스트와 음성 프로필을 모델에 입력
            if model_id == "voice_design":
                # Voice Design: 음성 설명을 입력으로 사용
                audio_tokens = model.generate(
                    text=text,
                    voice_description=voice_description,
                    language=language,
                    speed=speed,
                    temperature=kwargs.get("temperature", 0.7)
                )
            else:
                # 다른 모델의 경우
                audio_tokens = model.generate(
                    text=text,
                    language=language,
                    **kwargs
                )

            # 토큰을 오디오로 디코딩
            audio = model.decode(audio_tokens)

        return audio
```

### Step 2.2: 의존성 추가

**파일:** `requirements.txt`에 추가

```
# 실제 모델 로드를 위한 의존성
torch>=2.0.0
torchaudio>=2.0.0
transformers>=4.30.0
safetensors>=0.3.0
accelerate>=0.20.0
```

**설치:**
```bash
pip install torch torchaudio transformers>=4.30.0 safetensors accelerate
```

---

## Phase 3: synthesis.py 업데이트

### Step 3.1: voice_design 엔드포인트 실제 구현으로 변경

**파일:** `src/api/routes/synthesis.py`

**변경사항:**

```python
# ===== BEFORE (Mock 오디오) =====
@router.post("/synthesis/voice_design", response_model=VoiceDesignResponse)
async def synthesize_voice_design(
    request: VoiceDesignRequest,
    http_request: Request,
    manager: ModelManager = Depends(get_model_manager),
) -> VoiceDesignResponse:

    # ... 검증 코드 ...

    # Generate audio (mock for MVP)
    word_count = len(request.text.split())
    estimated_duration = max(1.0, word_count / 3.5)
    audio_data = generate_mock_audio(estimated_duration)  # ← Mock!

    # ===== AFTER (실제 오디오) =====

@router.post("/synthesis/voice_design", response_model=VoiceDesignResponse)
async def synthesize_voice_design(
    request: VoiceDesignRequest,
    http_request: Request,
    manager: ModelManager = Depends(get_model_manager),
) -> VoiceDesignResponse:

    # ... 검증 코드는 동일 ...

    # Generate audio with real model
    try:
        audio_data = manager.synthesize(
            model_id=request.model_id,
            text=request.text,
            voice_description=request.voice_description,
            language=language,
            speed=request.speed,
            temperature=request.temperature
        )
    except RuntimeError as e:
        raise ModelNotFoundException(f"Model synthesis failed: {str(e)}")

    # 나머지 코드는 동일...
```

### Step 3.2: 다른 엔드포인트도 동일하게 업데이트

- `synthesize_custom_voice` (line ~180)
- `synthesize_voice_clone` (line ~280)

모두 `generate_mock_audio()` → `manager.synthesize()` 변경

### Step 3.3: generate_mock_audio 함수 제거

```python
# 삭제할 코드 (라인 52-72)
def generate_mock_audio(duration_seconds: float = 3.0) -> np.ndarray:
    """Generate mock audio for MVP testing."""
    # 이 함수는 완전히 제거하면 됨
```

---

## Phase 4: 환경 변수 및 설정 확인

### Step 4.1: .env 파일 확인

```bash
# .env 파일 생성/확인
cat > .env << 'EOF'
MODEL_WEIGHTS_PATH=./models/weights
AUDIO_OUTPUT_PATH=./outputs/synthesis
UPLOAD_PATH=./uploads
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
DEVICE=cuda  # GPU 사용 (cuda 또는 cpu)
DTYPE=float16  # float16 (빠름) 또는 float32 (정확도)
MAX_CONCURRENT_REQUESTS=4  # GPU 메모리 고려해 줄임
MODEL_UNLOAD_TIMEOUT_MINUTES=30
EOF
```

### Step 4.2: GPU 메모리 확인

```bash
# GPU 상태 확인
nvidia-smi

# 필요한 메모리:
# - Voice Design 1.7B: 3.4GB (float16), 6.8GB (float32)
# - 최소 권장: 8GB VRAM
```

---

## Phase 5: 테스트 실행

### Step 5.1: 서버 시작 (실제 모델 로드)

```bash
# 서버 시작
python3 -m uvicorn src.main:app --reload --port 8000

# 예상 출력:
# Loading voice_design from ./models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign...
# ✅ voice_design loaded successfully on cuda:0
```

### Step 5.2: 간단한 테스트

```bash
# 테스트 요청
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is a test.",
    "language": "en",
    "voice_description": "A calm and professional male voice",
    "speed": 1.0,
    "temperature": 0.7,
    "model_id": "voice_design"
  }' | python3 -m json.tool
```

**예상 응답 (실제 모델):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/voice_design_20260204_150000_abc123.wav",
  "duration_seconds": 3.5,
  "sample_rate_hz": 24000,
  "synthesis_time_ms": 2500,
  "request_id": "req_abc123"
}
```

**차이점:**
- ❌ 이전: `synthesis_time_ms: 10` (Mock)
- ✅ 이제: `synthesis_time_ms: 2500` (실제 모델)

### Step 5.3: 음성 파일 검증

```bash
# 생성된 파일이 실제 음성인지 확인
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 \
  outputs/synthesis/voice_design_20260204_150000_abc123.wav

# 파일 크기도 확인 (Mock은 ~70KB, 실제는 더 클 수 있음)
ls -lh outputs/synthesis/voice_design_20260204_150000_abc123.wav
```

---

## Phase 6: 테스트 통과

### Step 6.1: 모든 테스트 실행

```bash
python3 -m pytest tests/ -v --tb=short
```

**목표:**
```
===== 121 passed in X.XXs =====
```

**예상 테스트 실행 시간:**
- Mock 모델: 0.5초 (빠름)
- 실제 모델: 30-60초 (모델 로드 + 합성 시간)

### Step 6.2: 성능 테스트

```bash
# 합성 시간 측정
time curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{"text":"Test","language":"en","voice_description":"Professional voice"}'

# 예상:
# - 첫 요청: 30-40초 (모델 로드)
# - 이후 요청: 2-5초 (합성만)
```

---

## Phase 7: 3가지 프롬프트 스타일 테스트

### Step 7.1: 실제 음성으로 재테스트

```bash
#!/bin/bash

# 이전 테스트 스크립트를 다시 실행
/tmp/voice_design_test.sh

# 이제 실제 음성이 생성됨
```

**예상 결과:**
- ✅ 3개 파일이 실제 음성 데이터 (440Hz 사인파가 아님)
- ✅ 파일 크기가 훨씬 클 것 (수백KB 이상)
- ✅ 음성 특성이 프롬프트에 반영됨

---

## 문제 해결

### 문제 1: 모델 다운로드 실패

```bash
# Git LFS 설치 필요
brew install git-lfs  # macOS
# 또는
apt-get install git-lfs  # Linux

git lfs install
```

### 문제 2: CUDA 메모리 부족

```python
# src/config.py에서
MODEL_DTYPE = "float32"  # float16 대신 사용
# 또는 GPU 메모리 늘리기 필요
```

### 문제 3: 모델 로드 시간 초과

```python
# src/config.py에서
API_TIMEOUT_SECONDS = 120  # 60 → 120으로 증가
```

### 문제 4: ImportError (transformers)

```bash
pip install --upgrade transformers safetensors
```

---

## 성공 지표

| 체크 항목 | 상태 |
|----------|------|
| 모델 가중치 다운로드 | ✅ |
| ModelManager 실제 구현 | ✅ |
| synthesis.py 업데이트 | ✅ |
| 테스트 121개 모두 통과 | ✅ |
| 3가지 프롬프트 스타일 동작 | ✅ |
| 실제 음성 파일 생성 | ✅ |
| 합성 시간 > 1초 | ✅ |

---

## 주의사항

⚠️ **GPU 요구사항:**
- 최소: 8GB VRAM
- 권장: 16GB VRAM

⚠️ **저장공간:**
- 모델 가중치: ~7GB
- 생성된 음성: 무제한

⚠️ **처음 실행 시간:**
- 모델 로드: 30-60초
- 이후 요청: 2-5초

---

## 다음 단계 (이후 최적화)

1. 모델 양자화 (quantization) - 속도 개선
2. 배치 처리 - 처리량 증가
3. 모델 캐싱 최적화
4. 스트리밍 오디오 지원
5. 다중 GPU 지원

