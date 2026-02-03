# 실제 모델 통합 체크리스트 (Real Model Integration Checklist)

## 🚨 현재 상황

```
❌ Mock 오디오만 생성 중 (440Hz 사인파)
❌ 실제 TTS 모델 사용 안 함
❌ 모델 가중치 다운로드 안 됨
✅ 검증 로직 정상
✅ API 엔드포인트 구현 완료
✅ 테스트 121개 준비 완료
```

---

## 📋 필수 작업 (8단계)

### ✅ 1단계: 모델 가중치 다운로드 (30-45분)

**작업:**
```bash
# 1.1: 디렉토리 생성
mkdir -p models/weights
cd models/weights

# 1.2: Qwen3-TTS 모델 다운로드
git clone https://huggingface.co/Alibaba-NLP/Qwen3-TTS-12Hz-1.7B-VoiceDesign
cd Qwen3-TTS-12Hz-1.7B-VoiceDesign

# 1.3: 파일 확인
ls -lh
```

**확인 사항:**
- [ ] model.safetensors 파일 존재 (3.4GB)
- [ ] config.json 파일 존재
- [ ] 파일 크기가 예상치와 일치

**문제 해결:**
```bash
# Git LFS 설치 (safetensors 다운로드용)
brew install git-lfs  # macOS
apt-get install git-lfs  # Linux
git lfs install
```

---

### ✅ 2단계: ModelManager 업데이트 (30-40분)

**파일:** `src/models/model_manager.py`

**필수 변경사항:**

```python
# 추가할 임포트
import torch
from transformers import AutoModel, AutoTokenizer
import numpy as np

# 클래스 전체 재작성 (~80줄 변경)
class ModelManager:
    def __init__(self):
        self.models = {}
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.dtype = torch.float16 if self.device.type == "cuda" else torch.float32

    def load_model(self, model_id: str):
        """실제 모델 로드"""
        if model_id in self.models:
            return self.models[model_id]

        model_paths = {
            "voice_design": "./models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
            "custom_voice_large": "./models/weights/Qwen3-TTS-12Hz-1.7B-CustomVoice",
            "voice_clone_large": "./models/weights/Qwen3-TTS-12Hz-1.7B-Base",
        }

        model_path = model_paths.get(model_id)
        if not model_path:
            raise ValueError(f"Unknown model: {model_id}")

        print(f"Loading {model_id}...")
        model = AutoModel.from_pretrained(
            model_path,
            trust_remote_code=True,
            torch_dtype=self.dtype,
            device_map="auto"
        ).eval()

        self.models[model_id] = {
            "model": model,
            "model_id": model_id,
            "device": self.device
        }

        print(f"✅ {model_id} loaded on {self.device}")
        return self.models[model_id]

    def synthesize(self, model_id: str, text: str, voice_description: str = None,
                   language: str = "en", speed: float = 1.0, **kwargs):
        """실제 음성 합성"""
        model_info = self.load_model(model_id)
        model = model_info["model"]

        with torch.no_grad():
            if model_id == "voice_design":
                audio_tokens = model.generate(
                    text=text,
                    voice_description=voice_description,
                    language=language,
                    speed=speed,
                    temperature=kwargs.get("temperature", 0.7)
                )
            else:
                audio_tokens = model.generate(
                    text=text,
                    language=language,
                    **kwargs
                )

            audio = model.decode(audio_tokens)

        return audio  # numpy array 반환
```

**확인 사항:**
- [ ] AutoModel 임포트 정상
- [ ] torch 임포트 정상
- [ ] synthesize() 메서드 구현됨
- [ ] generate_mock_audio()는 여기서 사용 안 함

---

### ✅ 3단계: synthesis.py 업데이트 (20-30분)

**파일:** `src/api/routes/synthesis.py`

**변경 대상:**
1. synthesize_voice_design() (라인 75-155)
2. synthesize_custom_voice() (라인 180-250)
3. synthesize_voice_clone() (라인 280-350)

**변경 방식 (각 엔드포인트마다):**

```python
# 이전 (Mock):
audio_data = generate_mock_audio(estimated_duration)

# 변경 후 (Real):
audio_data = manager.synthesize(
    model_id=request.model_id,
    text=request.text,
    voice_description=request.voice_description,  # voice_design만
    language=language,
    speed=request.speed,
    temperature=request.temperature
)
```

**삭제할 함수:**
- generate_mock_audio() (라인 52-72) 완전 삭제

**확인 사항:**
- [ ] 3개 엔드포인트 모두 업데이트됨
- [ ] generate_mock_audio() 호출 제거됨
- [ ] manager.synthesize() 호출 추가됨
- [ ] 에러 처리 추가됨

---

### ✅ 4단계: 의존성 설치 (10-15분)

**파일:** `requirements.txt` 업데이트

**추가할 라인:**
```
torch>=2.0.0
torchaudio>=2.0.0
transformers>=4.30.0
safetensors>=0.3.0
accelerate>=0.20.0
```

**설치 실행:**
```bash
pip install torch torchaudio transformers>=4.30.0 safetensors accelerate
```

**검증:**
```bash
python3 -c "import torch; print(f'CUDA Available: {torch.cuda.is_available()}')"
python3 -c "import transformers; print('✅ Transformers installed')"
```

**확인 사항:**
- [ ] torch 설치됨
- [ ] transformers 설치됨
- [ ] CUDA 사용 가능한지 확인됨

---

### ✅ 5단계: 환경 설정 (5분)

**파일:** `.env` 생성/업데이트

```bash
# .env 파일 생성
cat > .env << 'EOF'
MODEL_WEIGHTS_PATH=./models/weights
AUDIO_OUTPUT_PATH=./outputs/synthesis
UPLOAD_PATH=./uploads
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
DEVICE=cuda
DTYPE=float16
MAX_CONCURRENT_REQUESTS=4
MODEL_UNLOAD_TIMEOUT_MINUTES=30
EOF
```

**GPU 메모리 요구사항:**
- 최소: 8GB VRAM
- 권장: 16GB VRAM

**확인 사항:**
- [ ] .env 파일 존재
- [ ] MODEL_WEIGHTS_PATH 올바름
- [ ] GPU 메모리 충분
- [ ] DEVICE 설정 (cuda 또는 cpu)

---

### ✅ 6단계: 실제 모델 테스트 (15-20분)

**서버 시작:**
```bash
# 터미널 1: API 서버 시작
cd /Users/june/Desktop/qwen3\ tts/my-project
python3 -m uvicorn src.main:app --reload --port 8000
```

**예상 출력:**
```
Loading voice_design from ./models/weights/Qwen3-TTS-12Hz-1.7B-VoiceDesign...
✅ voice_design loaded successfully on cuda
```

**테스트 요청 (터미널 2):**
```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is a real voice synthesis test.",
    "language": "en",
    "voice_description": "A calm and professional male voice",
    "speed": 1.0,
    "temperature": 0.7,
    "model_id": "voice_design"
  }' | python3 -m json.tool
```

**확인 사항:**
```json
{
  "status": "success",
  "audio_path": "outputs/synthesis/voice_design_20260204_XXXXXX_XXXXXX.wav",
  "duration_seconds": 4.0,  // 실제 값
  "sample_rate_hz": 24000,
  "synthesis_time_ms": 2500,  // ← 1000ms 이상이어야 함 (Mock은 10ms)
  "request_id": "req_XXXX"
}
```

**생성된 음성 파일 확인:**
```bash
# 파일 크기 확인 (Mock: 70KB, Real: >500KB)
ls -lh outputs/synthesis/voice_design_*.wav

# 파일이 실제 오디오인지 확인
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 \
  outputs/synthesis/voice_design_XXXXXX_XXXXXX.wav
```

**확인 사항:**
- [ ] synthesis_time_ms > 1000ms
- [ ] 파일 크기 > 500KB
- [ ] 파일이 재생 가능한 WAV 형식

---

### ✅ 7단계: 모든 테스트 실행 (30-60분)

**테스트 실행:**
```bash
python3 -m pytest tests/ -v --tb=short
```

**예상 결과:**
```
====== 121 passed in XX.XXs ======
```

**만약 테스트 실패하면:**
```bash
# 특정 테스트만 실행
python3 -m pytest tests/integration/test_synthesis_endpoints.py -v

# 상세 정보로 실행
python3 -m pytest tests/ -vv --tb=long
```

**확인 사항:**
- [ ] 모든 121개 테스트 통과
- [ ] 실패한 테스트 없음
- [ ] 경고 메시지 없음

---

### ✅ 8단계: 3가지 프롬프트 스타일 검증 (10-15분)

**테스트 대본:**
```
"Life is a journey of endless possibilities and meaningful connections."
```

**Style 1: 서술형**
```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Life is a journey of endless possibilities and meaningful connections.",
    "language": "en",
    "voice_description": "A thoughtful male voice in his early 30s with calm and intellectual tone. The voice carries airy texture, whispering-like yet crystal clear. Warm and empathetic, as if sharing life wisdom.",
    "speed": 1.0,
    "temperature": 0.7
  }'
```

**Style 2: 키워드형**
```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Life is a journey of endless possibilities and meaningful connections.",
    "language": "en",
    "voice_description": "Male, 30s, calm, intellectual, airy texture, clear diction, warm, reflective, narrative, studio quality, trustworthy, gentle",
    "speed": 1.0,
    "temperature": 0.7
  }'
```

**Style 3: 기술적 파라미터**
```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Life is a journey of endless possibilities and meaningful connections.",
    "language": "en",
    "voice_description": "Male voice, early 30s. Stability: 75-80% for consistent tone. Clarity: 85%+ to preserve airy texture. Style exaggeration: 10-15% to avoid over-emotionalization.",
    "speed": 1.0,
    "temperature": 0.65
  }'
```

**확인 사항:**
- [ ] Style 1 파일 생성 ✅
- [ ] Style 2 파일 생성 ✅
- [ ] Style 3 파일 생성 ✅
- [ ] 모두 실제 음성 (440Hz 아님) ✅
- [ ] synthesis_time_ms > 1000ms ✅

---

## 🎯 최종 검증 체크리스트

```
음성 생성:
  ✅ 모든 엔드포인트에서 실제 음성 생성
  ✅ synthesis_time_ms > 1000ms (실제 모델 레이턴시)
  ✅ 파일 크기 > 500KB (real audio, not sine wave)
  ✅ 파일 재생 가능 (valid WAV format)

테스트:
  ✅ 121/121 모든 테스트 통과
  ✅ 경고/에러 없음
  ✅ 실제 모델 로드 로그 출력

프롬프트 스타일:
  ✅ Descriptive style 작동
  ✅ Keyword style 작동
  ✅ Technical parameters style 작동

성능:
  ✅ 첫 요청: 30-40초 (모델 로드 포함)
  ✅ 이후 요청: 2-5초 (캐시된 모델)
  ✅ GPU 메모리 정상
```

---

## ⚠️ 예상 문제 & 해결책

### 문제 1: 모델 다운로드 실패
```bash
# Git LFS 설치
brew install git-lfs
git lfs install
```

### 문제 2: CUDA 메모리 부족
```python
# src/config.py에서
DTYPE = "float32"  # float16 대신
```

### 문제 3: 모델 로드 타임아웃
```python
# src/config.py에서
API_TIMEOUT_SECONDS = 120  # 60에서 증가
```

### 문제 4: ImportError
```bash
pip install --upgrade torch transformers
```

---

## 📈 진행 상황 추적

| 단계 | 작업 | 상태 | 예상시간 |
|------|------|------|---------|
| 1 | 모델 다운로드 | ⏳ | 30-45분 |
| 2 | ModelManager 업데이트 | ⏳ | 30-40분 |
| 3 | synthesis.py 업데이트 | ⏳ | 20-30분 |
| 4 | 의존성 설치 | ⏳ | 10-15분 |
| 5 | 환경 설정 | ⏳ | 5분 |
| 6 | 모델 테스트 | ⏳ | 15-20분 |
| 7 | 전체 테스트 | ⏳ | 30-60분 |
| 8 | 스타일 검증 | ⏳ | 10-15분 |
| **총계** | | | **2-4시간** |

---

## 🚀 다음 단계 (완료 후)

완료되면:
1. 모든 121개 테스트 통과 ✅
2. 실제 음성 생성 확인 ✅
3. 3가지 프롬프트 스타일 검증 ✅
4. 프로덕션 준비 완료 ✅

그 다음:
- 모델 양자화 (속도 최적화)
- 배치 처리 구현
- 스트리밍 지원
- 다중 GPU 지원

---

**시작하기:** .ralph/specs/real_model_integration.md 참고

