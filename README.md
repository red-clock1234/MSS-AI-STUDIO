# MSS AI Studio

[한국어](#한국어) · [English](#english) · [Windows 설치 파일 / Windows installer](https://github.com/red-clock1234/MSS-AI-STUDIO/releases/tag/v24)

## 한국어

MSS AI Studio는 Windows에서 로컬 언어 모델과 대화하고, 내 질문·답변 데이터로 지원 모델을 미세 조정할 수 있는 데스크톱 앱입니다.

### 장점

- **로컬 모델로 채팅** — 모델과 실행 환경을 준비하면 채팅을 PC에서 처리합니다. 모델 카탈로그에서 GGUF 양자화 옵션을 골라 다운로드하거나, 호환되는 GGUF 파일을 가져올 수 있습니다.
- **대화와 데이터 관리** — 프로필별로 대화를 보관하고, 최근 대화를 검색하거나 이름을 바꿀 수 있습니다. 대화에서 고른 질문·답변을 학습 데이터로 저장하고, JSON·JSONL·CSV를 가져오거나 JSON으로 내보낼 수 있습니다.
- **한국어·영어 지원** — 설치기와 앱에서 한국어 또는 영어를 선택할 수 있습니다. 앱 화면 언어와 모델 답변 언어는 별도로 설정할 수 있습니다.

### 차별점

- **저장한 답변을 채팅에서 바로 활용** — 질문이 저장된 학습 데이터와 일치하면 해당 답변을 우선 사용할 수 있습니다. 자주 묻는 질문의 답을 추가하고 채팅에서 바로 확인할 수 있습니다.
- **데이터 준비부터 미세 조정까지 한 앱에서** — 저장한 질문·답변을 골라 지원 모델을 4비트 QLoRA로 미세 조정할 수 있습니다. 표준 학습과 Unsloth 가속 옵션을 제공하며, 미세 조정한 모델은 별도 변환을 거쳐 GGUF로 내보낼 수 있습니다.

### 설치 및 유의사항

1. [v24 릴리스](https://github.com/red-clock1234/MSS-AI-STUDIO/releases/tag/v24)의 **Assets**에서 `MSS-AI-Studio-Setup-v24.exe`를 다운로드해 실행합니다.
2. 앱에서 채팅용 모델과 실행 환경을 준비합니다. 기존 설치를 업데이트할 때는 앱을 종료한 뒤 설치기에서 기존 설치 폴더를 선택합니다.

- **인터넷과 저장 공간** — 모델과 실행 환경은 별도로 다운로드합니다. 첫 다운로드, 학습 환경 설치, 일부 GGUF 변환에는 인터넷과 여유 디스크 공간이 필요할 수 있습니다.
- **GPU와 모델 호환성** — v24의 내장 GGUF 실행 환경은 Windows x64용 NVIDIA CUDA 빌드를 사용합니다. 4비트 학습에는 CUDA 호환 NVIDIA GPU와 드라이버가 필요합니다. 필요한 VRAM은 모델 크기와 설정에 따라 달라집니다.
- **프로필과 개인정보** — 로컬 프로필에는 로그인 기반 접근 제어가 없습니다. 공유 PC에서 설치 폴더에 접근할 수 있는 사람은 저장된 대화를 볼 수 있으므로, 민감한 정보가 포함된 프로필과 학습 데이터는 공유하거나 공개 저장소에 올리지 마세요.
- **모델 이용 조건과 답변 품질** — 모델을 사용하거나 변환 결과를 배포하기 전에 해당 모델의 라이선스를 확인하세요. 생성 답변은 틀릴 수 있으므로 중요한 내용은 확인 후 사용하세요.

소스 실행, 테스트, Windows 빌드 방법은 [v24 개발 안내](MSS%20AI%20Studio%20v24/README.txt)를 참고하세요.

## English

MSS AI Studio is a Windows desktop app for chatting with local language models and fine-tuning supported models on your own question-and-answer data.

### Benefits

- **Chat with local models** — Once the model and runtime are set up, chat inference runs on your PC. Choose a GGUF quantization from the model catalog or import a compatible GGUF file.
- **Organize chats and training data** — Keep conversations in separate profiles, search recent chats, and rename them. Save selected Q&A pairs from a conversation as training data, import JSON, JSONL, or CSV files, and export data as JSON.
- **Korean and English support** — Both the installer and the app offer Korean and English. You can set the interface language and the model's reply language independently.

### What sets it apart

- **Use saved answers in chat right away** — When a question matches a saved training example, the app can prioritize the stored answer. Add an answer to a frequently asked question and try it in chat right away.
- **Prepare data and fine-tune in one app** — Select saved Q&A pairs and fine-tune a supported model with 4-bit QLoRA. Choose the standard training engine or Unsloth acceleration, then convert and export the fine-tuned model to GGUF.

### Installation and things to know

1. Download and run `MSS-AI-Studio-Setup-v24.exe` from **Assets** on the [v24 release page](https://github.com/red-clock1234/MSS-AI-STUDIO/releases/tag/v24).
2. Set up a chat model and runtime in the app. To update an existing installation, close the app and select the existing installation folder in the installer.

- **Internet access and storage** — Models and runtimes are downloaded separately. Initial downloads, training environment setup, and some GGUF conversions may require internet access and free disk space.
- **GPU and model compatibility** — The v24 built-in GGUF runtime uses an NVIDIA CUDA build for Windows x64. 4-bit training requires a CUDA-compatible NVIDIA GPU and driver. VRAM requirements vary by model size and settings.
- **Profiles and privacy** — Local profiles lack sign-in-based access controls. Anyone with access to the installation folder on a shared PC can read stored chats. Keep profiles and training data containing sensitive information out of shared locations and public repositories.
- **Model terms and answer quality** — Check each model's license before using it or distributing a converted model. Generated answers can be wrong, so verify important information before relying on it.

See the [v24 developer notes](MSS%20AI%20Studio%20v24/README.txt) for source setup, tests, and Windows build instructions.
