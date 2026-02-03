# Qwen3-TTS API 사용 가이드

## 목차
1. [시작하기](#시작하기)
2. [API 서버 실행](#api-서버-실행)
3. [기본 개념](#기본-개념)
4. [엔드포인트 상세 설명](#엔드포인트-상세-설명)
5. [실제 사용 예제](#실제-사용-예제)
6. [에러 처리](#에러-처리)
7. [고급 사용법](#고급-사용법)

---

## 시작하기

### 요구사항
- Python 3.9+
- FastAPI 및 의존성 설치됨
- curl 또는 REST 클라이언트

### 빠른 시작
```bash
# 서버 실행
cd /Users/june/Desktop/qwen3\ tts/my-project
python3 -m uvicorn src.main:app --reload --port 8000

# 다른 터미널에서 API 테스트
curl http://localhost:8000/health
```

---

## API 서버 실행

### 개발 모드 (자동 재로드)
```bash
python3 -m uvicorn src.main:app --reload --port 8000 --host 0.0.0.0
```

### 프로덕션 모드 (멀티워커)
```bash
python3 -m uvicorn src.main:app --workers 4 --port 8000 --host 0.0.0.0
```

### Swagger UI 접근
- 개발 중: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 서버 상태 확인
```bash
curl http://localhost:8000/health
```

응답:
```json
{
  "status": "healthy",
  "timestamp": "2026-02-04T12:00:00Z",
  "version": "1.0.0"
}
```

---

## 기본 개념

### 음성 합성 방식

#### 1. **Voice Design** - 자연어 설명으로 음성 생성
```
사용자 입력: "A warm, friendly female voice with British accent"
       ↓
    Voice Design 모델
       ↓
  커스텀 음성 생성
```

#### 2. **Custom Voice** - 프리셋 음성으로 합성
```
프리셋 스피커 선택: speaker_001 (Alex)
       ↓
    Custom Voice 모델
       ↓
  합성된 음성 생성
```

#### 3. **Voice Clone** - 음성 클로닝
```
Step 1: 참고 음성 업로드
       ↓
Step 2: 음성 클론 생성
       ↓
Step 3: 클론된 음성으로 합성
```

### 지원되는 언어
```
중국어 (zh), 영어 (en), 일본어 (ja), 한국어 (ko)
독일어 (de), 프랑스어 (fr), 러시아어 (ru), 포르투갈어 (pt)
스페인어 (es), 이탈리아어 (it)
```

### 응답 형식
모든 성공 응답:
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/voice_design_20240204_120000_abc123.wav",
  "duration_seconds": 3.5,
  "sample_rate_hz": 24000,
  "synthesis_time_ms": 1200,
  "request_id": "req_abc123"
}
```

모든 에러 응답:
```json
{
  "status": "error",
  "error_code": "ERROR_CODE",
  "message": "Human-readable error message",
  "details": [...],
  "request_id": "req_abc123"
}
```

---

## 엔드포인트 상세 설명

### 1. 헬스 체크 & 상태

#### GET /health
**목적:** 서버 상태 확인

```bash
curl http://localhost:8000/health
```

**응답 (200):**
```json
{
  "status": "healthy",
  "timestamp": "2026-02-04T12:00:00Z",
  "version": "1.0.0"
}
```

---

#### GET /models
**목적:** 사용 가능한 모델 목록 조회

```bash
curl http://localhost:8000/models
```

**응답 (200):**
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
      "loaded": false,
      "languages": ["zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"],
      "features": ["custom_voice", "instruction_control"],
      "available_speakers": 9
    },
    {
      "id": "voice_clone_large",
      "name": "Qwen3-TTS-12Hz-1.7B-Base",
      "size_gb": 3.4,
      "loaded": false,
      "languages": ["zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"],
      "features": ["voice_clone"],
      "max_reference_duration_seconds": 3
    }
  ]
}
```

---

### 2. 음성 합성 (Voice Design)

#### POST /synthesis/voice_design
**목적:** 자연어 설명으로 커스텀 음성 생성

**요청:**
```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "안녕하세요, Qwen3 TTS를 사용해주세요.",
    "language": "ko",
    "voice_description": "A young, energetic female voice with clear pronunciation and friendly tone",
    "speed": 1.0,
    "temperature": 0.7,
    "model_id": "voice_design"
  }'
```

**요청 파라미터:**
| 파라미터 | 타입 | 필수 | 범위 | 설명 |
|---------|------|------|------|------|
| text | string | O | 1-1000자 | 합성할 텍스트 |
| language | string | O | 10개 언어 | 언어 코드 (zh, en, ja, ko, de, fr, ru, pt, es, it) |
| voice_description | string | O | 20-500자 | 원하는 음성 특성 설명 |
| speed | float | X | 0.5-2.0 | 음성 속도 (기본값: 1.0) |
| temperature | float | X | 0.1-1.0 | 음성 변동성 (기본값: 0.7) |
| model_id | string | X | - | 사용할 모델 (기본값: voice_design) |

**응답 (200):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/voice_design_20240204_120000_abc123.wav",
  "duration_seconds": 3.2,
  "sample_rate_hz": 24000,
  "synthesis_time_ms": 1850,
  "request_id": "req_abc123"
}
```

**음성 설명 예제:**
```
✅ 좋은 예:
- "A warm, friendly female voice with British accent, speaking at normal speed"
- "Young male voice, American accent, enthusiastic and energetic, clear pronunciation"
- "Elderly female voice, wise and patient, calm speaking style"

❌ 나쁜 예:
- "nice voice" (너무 짧음)
- "a voice" (너무 모호함)
- "voice" (설명 부족)
```

**에러 응답 (400):**
```json
{
  "status": "error",
  "error_code": "INVALID_VOICE_DESCRIPTION",
  "message": "voice_description must be at least 20 characters",
  "details": [
    {
      "field": "voice_description",
      "type": "value_error",
      "message": "voice_description must be at least 20 characters"
    }
  ],
  "request_id": "req_abc123"
}
```

---

### 3. 음성 합성 (Custom Voice)

#### GET /speakers
**목적:** 사용 가능한 프리셋 스피커 목록 조회

```bash
curl http://localhost:8000/speakers
```

**응답 (200):**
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

---

#### POST /synthesis/custom_voice
**목적:** 프리셋 음성으로 텍스트 합성

**요청:**
```bash
curl -X POST http://localhost:8000/synthesis/custom_voice \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is a test message.",
    "language": "en",
    "speaker_id": "speaker_001",
    "speaker_instruction": "Speak with enthusiasm and energy",
    "speed": 1.0,
    "emotion": "happy",
    "model_id": "custom_voice_large"
  }'
```

**요청 파라미터:**
| 파라미터 | 타입 | 필수 | 값 | 설명 |
|---------|------|------|-----|------|
| text | string | O | 1-1000자 | 합성할 텍스트 |
| language | string | O | 10개 언어 | 언어 코드 |
| speaker_id | string | O | speaker_001~009 | 프리셋 스피커 ID |
| speaker_instruction | string | X | - | 음성 제어 지시사항 (자연어) |
| speed | float | X | 0.5-2.0 | 음성 속도 (기본값: 1.0) |
| emotion | string | X | 6개 감정 | 감정 (neutral, happy, sad, angry, calm, excited) |
| model_id | string | X | - | 사용할 모델 |

**감정 옵션:**
| 감정 | 설명 | 음성 특성 |
|------|------|----------|
| neutral | 자연스러운 음성 | 표준 음성 |
| happy | 행복함 | 높은 음역, 빠른 속도, 밝은 톤 |
| sad | 슬픔 | 낮은 음역, 느린 속도, 침울한 톤 |
| angry | 분노 | 강한 음성, 끊긴 리듬, 집중적 |
| calm | 차분함 | 느린 속도, 부드러운 톤, 편안함 |
| excited | 흥분 | 높은 에너지, 강조, 빠른 속도 |

**응답 (200):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/custom_voice_20240204_120015_def456.wav",
  "duration_seconds": 2.8,
  "sample_rate_hz": 24000,
  "speaker_used": "speaker_001",
  "synthesis_time_ms": 1200,
  "request_id": "req_def456"
}
```

**스피커 지시사항 예제:**
```
✅ 좋은 예:
- "Speak with enthusiasm and energy, slightly faster pace"
- "Use a calm, reassuring tone, speak slowly for clarity"
- "Professional news anchor style, clear and authoritative"
- "Storytelling style with emotional expression"

❌ 나쁜 예:
- "better" (모호함)
- "good voice" (지시사항 아님)
```

---

### 4. 음성 클로닝

#### POST /voice_clone/upload_reference
**목적:** 참고 음성 파일 업로드

**요청:**
```bash
curl -X POST http://localhost:8000/voice_clone/upload_reference \
  -F "file=@/path/to/your/voice.wav" \
  -F "speaker_name=MyVoice" \
  -F "language=en"
```

**파라미터:**
| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| file | file | O | WAV 파일 (3-5초 권장) |
| speaker_name | string | O | 스피커 이름 |
| language | string | O | 음성 언어 |

**응답 (200):**
```json
{
  "status": "success",
  "upload_id": "upload_abc123",
  "file_path": "/uploads/reference_voices/myvoice_abc123.wav",
  "duration_seconds": 4.2,
  "message": "Use this file path in /voice_clone/create_prompt"
}
```

---

#### POST /voice_clone/create_prompt
**목적:** 업로드된 음성에서 음성 임베딩 생성

**요청:**
```bash
curl -X POST http://localhost:8000/voice_clone/create_prompt \
  -H "Content-Type: application/json" \
  -d '{
    "reference_audio_path": "/uploads/reference_voices/myvoice_abc123.wav",
    "speaker_name": "MyVoice",
    "language": "en",
    "model_id": "voice_clone_large"
  }'
```

**요청 파라미터:**
| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| reference_audio_path | string | O | 업로드된 음성 파일 경로 |
| speaker_name | string | O | 스피커 이름 (구분용) |
| language | string | O | 음성 언어 |
| model_id | string | X | 사용할 모델 |

**응답 (200):**
```json
{
  "status": "success",
  "voice_clone_id": "clone_xyz789",
  "speaker_name": "MyVoice",
  "reference_duration_seconds": 4.2,
  "created_at": "2026-02-04T12:00:00Z",
  "message": "Voice clone created successfully. Use clone_id in synthesis requests."
}
```

---

#### POST /synthesis/voice_clone
**목적:** 클론된 음성으로 텍스트 합성

**요청:**
```bash
curl -X POST http://localhost:8000/synthesis/voice_clone \
  -H "Content-Type: application/json" \
  -d '{
    "text": "I can now speak in my own voice!",
    "language": "en",
    "voice_clone_id": "clone_xyz789",
    "speed": 1.0,
    "emotion": "neutral",
    "model_id": "voice_clone_large"
  }'
```

**요청 파라미터:**
| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| text | string | O | 합성할 텍스트 |
| language | string | O | 언어 코드 |
| voice_clone_id | string | O | voice_clone/create_prompt에서 받은 ID |
| speed | float | X | 음성 속도 |
| emotion | string | X | 감정 |
| model_id | string | X | 사용할 모델 |

**응답 (200):**
```json
{
  "status": "success",
  "audio_path": "/outputs/synthesis/voice_clone_20240204_120030_ghi789.wav",
  "duration_seconds": 3.2,
  "sample_rate_hz": 24000,
  "voice_clone_id": "clone_xyz789",
  "synthesis_time_ms": 1500,
  "request_id": "req_ghi789"
}
```

---

### 5. 오디오 관리

#### GET /audio/list
**목적:** 생성된 모든 오디오 파일 목록 조회

```bash
curl http://localhost:8000/audio/list
```

**응답 (200):**
```json
{
  "total_files": 42,
  "total_size_mb": 120.5,
  "files": [
    {
      "audio_id": "abc123",
      "filename": "voice_design_20240204_120000_abc123.wav",
      "path": "/outputs/synthesis/voice_design_20240204_120000_abc123.wav",
      "size_bytes": 184320,
      "duration_seconds": 4.2,
      "created_at": "2026-02-04T12:00:00Z",
      "synthesis_type": "voice_design",
      "speaker_id": null,
      "clone_id": null
    }
  ]
}
```

---

#### GET /audio/{audio_id}
**목적:** 오디오 파일 다운로드

```bash
curl http://localhost:8000/audio/abc123 --output my_audio.wav
```

**응답:**
- (200) WAV 파일 바이너리 데이터
- (404) 파일을 찾을 수 없음

---

#### DELETE /audio/{audio_id}
**목적:** 오디오 파일 삭제

```bash
curl -X DELETE http://localhost:8000/audio/abc123
```

**응답 (200):**
```json
{
  "status": "success",
  "message": "Audio file deleted successfully"
}
```

---

## 실제 사용 예제

### 예제 1: Voice Design으로 음성 생성

```bash
#!/bin/bash

# 요청 보내기
RESPONSE=$(curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Welcome to Qwen3 Text-to-Speech API!",
    "language": "en",
    "voice_description": "A professional female voice with clear pronunciation and calm tone",
    "speed": 1.0,
    "temperature": 0.7
  }')

echo "Response:"
echo "$RESPONSE" | python3 -m json.tool

# 오디오 파일 경로 추출
AUDIO_PATH=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['audio_path'])")
echo "Audio saved at: $AUDIO_PATH"
```

---

### 예제 2: Custom Voice로 여러 감정으로 합성

```bash
#!/bin/bash

EMOTIONS=("neutral" "happy" "sad" "calm" "excited")

for emotion in "${EMOTIONS[@]}"; do
  echo "Generating speech with $emotion emotion..."

  curl -X POST http://localhost:8000/synthesis/custom_voice \
    -H "Content-Type: application/json" \
    -d "{
      \"text\": \"Hello, I am speaking with $emotion emotion.\",
      \"language\": \"en\",
      \"speaker_id\": \"speaker_001\",
      \"emotion\": \"$emotion\",
      \"speed\": 1.0
    }" | python3 -m json.tool

  echo ""
done
```

---

### 예제 3: Voice Clone 전체 워크플로우

```bash
#!/bin/bash

echo "Step 1: Upload reference audio"
UPLOAD_RESPONSE=$(curl -X POST http://localhost:8000/voice_clone/upload_reference \
  -F "file=@/path/to/my_voice.wav" \
  -F "speaker_name=MyCustomVoice" \
  -F "language=en")

echo "$UPLOAD_RESPONSE" | python3 -m json.tool
FILE_PATH=$(echo "$UPLOAD_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['file_path'])")

echo ""
echo "Step 2: Create voice clone prompt"
CLONE_RESPONSE=$(curl -X POST http://localhost:8000/voice_clone/create_prompt \
  -H "Content-Type: application/json" \
  -d "{
    \"reference_audio_path\": \"$FILE_PATH\",
    \"speaker_name\": \"MyCustomVoice\",
    \"language\": \"en\"
  }")

echo "$CLONE_RESPONSE" | python3 -m json.tool
CLONE_ID=$(echo "$CLONE_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['voice_clone_id'])")

echo ""
echo "Step 3: Synthesize with cloned voice"
SYNTHESIS_RESPONSE=$(curl -X POST http://localhost:8000/synthesis/voice_clone \
  -H "Content-Type: application/json" \
  -d "{
    \"text\": \"This is me speaking with my own voice!\",
    \"language\": \"en\",
    \"voice_clone_id\": \"$CLONE_ID\"
  }")

echo "$SYNTHESIS_RESPONSE" | python3 -m json.tool
AUDIO_PATH=$(echo "$SYNTHESIS_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['audio_path'])")

echo ""
echo "Generated audio saved at: $AUDIO_PATH"
```

---

### 예제 4: Python에서 사용

```python
import requests
import json

BASE_URL = "http://localhost:8000"

# 1. Voice Design으로 음성 생성
def synthesize_with_voice_design(text, language, description):
    response = requests.post(
        f"{BASE_URL}/synthesis/voice_design",
        json={
            "text": text,
            "language": language,
            "voice_description": description,
            "speed": 1.0,
            "temperature": 0.7
        }
    )
    return response.json()

# 2. Custom Voice로 합성
def synthesize_with_custom_voice(text, language, speaker_id, emotion):
    response = requests.post(
        f"{BASE_URL}/synthesis/custom_voice",
        json={
            "text": text,
            "language": language,
            "speaker_id": speaker_id,
            "emotion": emotion,
            "speed": 1.0
        }
    )
    return response.json()

# 3. 오디오 파일 다운로드
def download_audio(audio_id, output_path):
    response = requests.get(f"{BASE_URL}/audio/{audio_id}")
    with open(output_path, 'wb') as f:
        f.write(response.content)
    print(f"Audio saved to {output_path}")

# 사용 예
if __name__ == "__main__":
    # Voice Design 사용
    result = synthesize_with_voice_design(
        text="Hello, World!",
        language="en",
        description="A warm, friendly female voice with British accent"
    )
    print(json.dumps(result, indent=2))

    # 오디오 다운로드
    if result["status"] == "success":
        audio_id = result["audio_path"].split("_")[-1].replace(".wav", "")
        download_audio(audio_id, "output.wav")
```

---

### 예제 5: JavaScript에서 사용

```javascript
const BASE_URL = "http://localhost:8000";

// Voice Design 합성
async function synthesizeVoiceDesign(text, language, description) {
  const response = await fetch(`${BASE_URL}/synthesis/voice_design`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      text: text,
      language: language,
      voice_description: description,
      speed: 1.0,
      temperature: 0.7
    })
  });

  return await response.json();
}

// Custom Voice 합성
async function synthesizeCustomVoice(text, language, speakerId, emotion) {
  const response = await fetch(`${BASE_URL}/synthesis/custom_voice`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      text: text,
      language: language,
      speaker_id: speakerId,
      emotion: emotion,
      speed: 1.0
    })
  });

  return await response.json();
}

// 사용 예
async function main() {
  // Voice Design 사용
  const result = await synthesizeVoiceDesign(
    "Hello, World!",
    "en",
    "A warm, friendly female voice"
  );

  console.log(result);

  if (result.status === "success") {
    console.log(`Audio saved at: ${result.audio_path}`);
    console.log(`Duration: ${result.duration_seconds} seconds`);
  }
}

main();
```

---

## 에러 처리

### 일반적인 에러 코드

| 에러 코드 | HTTP 상태 | 의미 | 해결 방법 |
|----------|-----------|------|---------|
| INVALID_TEXT | 400 | 텍스트가 비어있거나 너무 김 | 1-1000자 텍스트 제공 |
| INVALID_LANGUAGE | 400 | 지원하지 않는 언어 | 10개 지원 언어 중 선택 |
| INVALID_VOICE_DESCRIPTION | 400 | 음성 설명이 부적절 | 20-500자, 성별/액센트/감정 포함 |
| INVALID_SPEAKER_ID | 400 | 존재하지 않는 스피커 ID | GET /speakers로 확인 |
| INVALID_PARAMETER | 400 | 속도/온도 범위 초과 | speed: 0.5-2.0, temperature: 0.1-1.0 |
| MODEL_NOT_LOADED | 503 | 모델이 로드되지 않음 | 재시도 또는 모델 확인 |
| FILE_NOT_FOUND | 404 | 오디오 파일을 찾을 수 없음 | 파일 ID 확인 |
| INTERNAL_ERROR | 500 | 서버 내부 오류 | 로그 확인 및 재시도 |

### 에러 응답 예제

```bash
curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "",
    "language": "en",
    "voice_description": "A voice"
  }'
```

응답:
```json
{
  "status": "error",
  "error_code": "INVALID_TEXT",
  "message": "text cannot be empty",
  "details": [
    {
      "field": "text",
      "type": "value_error",
      "message": "text cannot be empty"
    }
  ],
  "request_id": "req_example123"
}
```

---

## 고급 사용법

### 요청 ID 추적
모든 응답에는 `request_id`가 포함되어 있어 서버 로그와 대응시킬 수 있습니다:

```bash
curl -X POST http://localhost:8000/synthesis/custom_voice \
  -H "Content-Type: application/json" \
  -d '{...}' | python3 -c "import sys, json; r=json.load(sys.stdin); print(f'Request ID: {r.get(\"request_id\")}')"
```

### 배치 처리 (동시 요청)

```bash
#!/bin/bash

TEXTS=("Hello" "Good morning" "How are you?")

for text in "${TEXTS[@]}"; do
  curl -X POST http://localhost:8000/synthesis/custom_voice \
    -H "Content-Type: application/json" \
    -d "{\"text\": \"$text\", \"language\": \"en\", \"speaker_id\": \"speaker_001\"}" &
done

wait  # 모든 요청 완료 대기
```

### 응답 시간 측정

```bash
time curl -X POST http://localhost:8000/synthesis/voice_design \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Test",
    "language": "en",
    "voice_description": "A professional female voice with clear pronunciation"
  }' | python3 -m json.tool
```

### 오디오 파일 자동 다운로드

```python
import requests
import json
from pathlib import Path

def synthesis_and_download(text, language, output_dir="."):
    # 음성 합성
    response = requests.post(
        "http://localhost:8000/synthesis/custom_voice",
        json={
            "text": text,
            "language": language,
            "speaker_id": "speaker_001"
        }
    )

    result = response.json()
    if result["status"] != "success":
        raise Exception(f"Synthesis failed: {result['message']}")

    # 오디오 파일 경로에서 ID 추출
    audio_path = result["audio_path"]
    audio_id = audio_path.split("_")[-1].replace(".wav", "")

    # 오디오 다운로드
    audio_response = requests.get(f"http://localhost:8000/audio/{audio_id}")
    output_file = Path(output_dir) / f"{audio_id}.wav"
    output_file.write_bytes(audio_response.content)

    return {
        "audio_file": str(output_file),
        "duration": result["duration_seconds"],
        "synthesis_time_ms": result["synthesis_time_ms"]
    }

# 사용
result = synthesis_and_download("Hello World", "en")
print(f"Saved to: {result['audio_file']}")
print(f"Duration: {result['duration']} seconds")
```

---

## 팁과 트릭

### 1. 여러 언어로 같은 내용 합성
```bash
LANGUAGES=("en" "zh" "ja" "ko" "es" "fr")

for lang in "${LANGUAGES[@]}"; do
  curl -X POST http://localhost:8000/synthesis/custom_voice \
    -H "Content-Type: application/json" \
    -d "{
      \"text\": \"Hello\",
      \"language\": \"$lang\",
      \"speaker_id\": \"speaker_001\"
    }"
done
```

### 2. 문단을 여러 부분으로 나누어 합성
```python
def synthesize_paragraph(paragraph, language, max_length=500):
    """긴 문단을 여러 부분으로 나누어 합성"""
    sentences = paragraph.split(". ")
    current_text = ""
    results = []

    for sentence in sentences:
        if len(current_text) + len(sentence) > max_length:
            # 현재 텍스트 합성
            result = requests.post(
                "http://localhost:8000/synthesis/custom_voice",
                json={
                    "text": current_text,
                    "language": language,
                    "speaker_id": "speaker_001"
                }
            ).json()
            results.append(result)
            current_text = sentence + ". "
        else:
            current_text += sentence + ". "

    # 남은 텍스트 합성
    if current_text:
        result = requests.post(
            "http://localhost:8000/synthesis/custom_voice",
            json={
                "text": current_text,
                "language": language,
                "speaker_id": "speaker_001"
            }
        ).json()
        results.append(result)

    return results
```

### 3. 감정을 점진적으로 변경
```bash
EMOTIONS=("calm" "neutral" "happy" "excited")
TEXT="I am learning about emotions in speech synthesis"

for emotion in "${EMOTIONS[@]}"; do
  echo "Generating with emotion: $emotion"
  curl -X POST http://localhost:8000/synthesis/custom_voice \
    -H "Content-Type: application/json" \
    -d "{
      \"text\": \"$TEXT\",
      \"language\": \"en\",
      \"speaker_id\": \"speaker_001\",
      \"emotion\": \"$emotion\"
    }" | python3 -m json.tool | grep -E "(audio_path|emotion)"
done
```

---

## 문제 해결 (Troubleshooting)

### 서버가 응답하지 않음
```bash
# 1. 서버 실행 확인
ps aux | grep uvicorn

# 2. 포트 확인
lsof -i :8000

# 3. 서버 재시작
pkill -f uvicorn
python3 -m uvicorn src.main:app --reload --port 8000
```

### 모델 로드 실패
```bash
# 모델 가중치 확인
ls -la ./models/weights/

# 모델 디렉토리가 없으면 생성
mkdir -p ./models/weights
# 모델 가중치 다운로드 필요
```

### 오디오 파일 저장 실패
```bash
# 출력 디렉토리 확인
ls -la ./outputs/synthesis/

# 권한 확인
chmod 755 ./outputs/synthesis/

# 디스크 공간 확인
df -h
```

---

## 성능 최적화

### 모델 선택 가이드

| 시나리오 | 권장 모델 | 이유 |
|--------|---------|------|
| 실시간 채팅 | custom_voice_small | 빠름 (1.5초) |
| 고품질 음성 | custom_voice_large | 품질 우수 |
| 커스텀 음성 | voice_design | 유연함 |
| 개인 음성 | voice_clone | 높은 충실도 |

### 동시 요청 제한
- 기본값: 10개 동시 요청
- 초과 시 큐에서 대기

---

## 추가 리소스

- API 스펙: `.ralph/specs/api_design.md`
- 모델 가이드: `.ralph/specs/model_integration.md`
- 테스트 명세: `.ralph/specs/test_specifications.md`
- Swagger UI: `http://localhost:8000/docs`

