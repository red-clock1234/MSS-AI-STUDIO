# MSS AI Studio

Windows용 로컬 AI 데스크톱 프로그램입니다.

## 기능

- GGUF 모델 검색 및 크기별 다운로드
- 프로필별 대화 기록
- 학습 데이터 편집과 JSON 내보내기
- Python, PyTorch CUDA, Unsloth 기반 Qwen3 1.7B QLoRA 학습
- 기존 설치 업데이트 시 모델, 프로필, 데이터, 가상 환경 유지

## 실행 및 빌드

Windows와 Python 3, .NET Framework C# 컴파일러가 필요합니다.
GPU 학습에는 NVIDIA 드라이버와 호환 PyTorch 환경이 필요합니다.
프로그램 실행은 `python desktop.py`로 시작합니다.

설치 파일을 만들려면 저장소 폴더에서 `python build.py`를 실행하세요.
결과는 `build/MSS-AI-Studio-Setup.exe`입니다.
설치 파일은 Python이 없을 때 python.org에서 Python 3.11을 내려받습니다.

## 데이터

모델, 사용자 프로필, 학습 데이터, 가상 환경은 설치 폴더에 보관합니다.
로그인 없는 프로필은 같은 PC 사용자 모두에게 공개됩니다.
개인 데이터와 모델 파일은 저장소에 올리지 마세요.

모델별 이용 조건은 각 모델의 원본 페이지에서 확인하세요.
학습 결과를 GGUF 채팅에 적용하려면 별도 변환이 필요합니다.

## GitHub 릴리스

앱은 시작 시 `red-clock1234/MSS-AI-STUDIO`의 최신 GitHub Release를 확인합니다.
새 버전은 `v14`처럼 숫자 태그로 발행하고 Setup.exe를 릴리스 자산에 첨부하세요.
코드의 `VERSION` 값도 새 버전에 맞춰 올리세요.
업데이트 버튼은 릴리스 페이지를 엽니다. 설치 파일은 사용자가 실행합니다.
