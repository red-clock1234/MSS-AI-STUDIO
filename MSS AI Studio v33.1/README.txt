MSS AI Studio v33.1

v33.1 변경 사항
앱, Windows 바로가기, 설치기에 새 MSS 로고를 적용했습니다.
앱이 33.1처럼 점을 포함한 업데이트 버전을 확인하고 현재 설치 폴더를 설치기에 전달합니다.
v33에서 처음 업데이트할 때는 앱을 종료한 뒤 v33.1 설치기를 열고 기존 설치 폴더를 선택하세요.

Windows 설치기 빌드
이 폴더에서 python work/package_v33.py 를 실행합니다.
.NET Framework의 C# 컴파일러로 work/Launcher-v33.1.cs를 Windows 실행 파일로 빌드합니다.
work/setup-v33.1.py를 setup.py라는 리소스로 포함하고 work/v33/studio.ico를 실행 파일의 아이콘으로 지정하세요.

처음 사용하기
1. 바탕화면의 MSS AI Studio를 열고 홈에서 준비 상태를 확인하세요.
2. 설치에서 GGUF 설치를 누르고 완료되면 모델 받기를 선택하세요.
3. 모델을 선택하고 모델 다운로드 → 대화용만을 누르세요. 처음에는 작은 파일로 시작하세요.
4. 모델 사용을 누르고 실행이 끝나면 첫 질문을 입력한 뒤 Enter를 누르세요.
5. 막히면 F1을 누르세요. 현재 화면을 설명하는 사용 안내가 열립니다.
웹 검색과 문서 학습은 선택 사항입니다. 대화만 할 때는 학습 파일이 필요하지 않습니다.

Getting started
Open Home to check setup. In Setup, install GGUF. Get a model and select Chat only.
Choose Use model. Wait for it to load, type your question and press Enter.
Press F1 for guidance, a glossary or keyboard shortcuts. Training packages are optional for chat.
To update, exit the app, select its current folder in the first field and leave the second empty.

앱 소스는 work/v33에 있습니다. Python 3.13과 Tk를 사용해 python work/v33/desktop.py 로 실행할 수 있습니다.
모델과 CUDA 환경은 별도로 다운로드합니다. 추천 모델별 근거 및 운영 체크리스트는 work/v33/models-guide.html 에 있습니다.
기존 폴더 업데이트는 프로그램 종료 후 설치기에서 기존 설치 폴더를 선택합니다.
패키지는 개인 데이터, 사용자 모델, 학습 어댑터를 포함하지 않습니다.

v33 사용 안내
빈 채팅의 대화, 질문, 글쓰기, 코딩 예시는 주제별로 30개입니다. 화살표로 넘기고 선택한 뒤 내용을 고쳐 보내세요.
오른쪽 위 프로필에서 개인 맞춤과 기억을 함께 관리합니다. 이전 개인 맞춤 내용은 기억으로 합쳐지고 기억 사용을 끄면 적용되지 않습니다.
기억은 전체 저장됩니다. 900자를 넘으면 대화 맥락에 맞는 일부를 우선 사용합니다. 학습 데이터에 직접 추가하면 다른 프로필과 공유됩니다.
답변 길이는 자동 및 18단계입니다. 추론을 제외한 답변의 공백과 서식 문자를 포함합니다. 실제 분량은 모델과 문맥에 따라 더 짧아질 수 있습니다.
문서와 웹페이지, 고정과 즐겨찾기는 현재 채팅 전용입니다. 폴더는 대화 설정이나 왼쪽 폴더 만들기에서 관리합니다.
답변을 기다리는 중 다른 화면과 채팅으로 이동할 수 있습니다. 동시에 하나의 답변을 생성하고 결과는 원래 채팅에 저장합니다.
답변 아래 형식에서 원문 복사 또는 정적 미리보기를 선택하세요. 미리보기에는 Chrome 또는 Edge가 필요합니다.
HTML 스크립트, 외부 자료, 외부 패키지, 상호작용은 지원하지 않습니다. JSX 미리보기는 React 코드를 별도 브라우저 환경에서 실행하므로 신뢰하는 코드만 미리 보세요.
React, React DOM, Babel과 각 라이선스는 preview_assets에 들어 있습니다.

Profile now combines preferences and memory. Documents, pins and favorites belong to the current chat. Use Chat settings for folders.
Choose from 30 prompts per topic and edit before sending. Reply length supports Auto and 18 character limits, excluding reasoning.
Preview requires Chrome or Edge. It is a static snapshot without external resources or HTML scripts. Only preview trusted JSX.

설정과 데이터
설정에서 항상 웹 검색과 항상 추론을 켜거나 끈 뒤 적용을 누릅니다. 웹 검색을 켜면 질문이 Bing으로 전송됩니다.
채팅창에서 변경한 값은 다른 채팅을 열면 설정의 기본값으로 돌아갑니다. 추론 지원 여부는 모델에 따라 다릅니다.
학습 정보에서 모델별 폴더를 선택할 수 있습니다. 처음 선택한 폴더에는 기존 자료를 복사하며 이후에는 해당 경로의 자료를 사용합니다.
기본 폴더로 복귀하면 원래 자료를 다시 표시합니다. 경로 사이에 변경분을 자동 동기화하지 않습니다.
직접 학습의 결과는 어댑터로 저장됩니다. 채팅에서 학습 가중치를 쓰려면 GGUF 내보내기 후 해당 모델로 전환하세요.
학습 직후 예시 출력은 학습 데이터 일부를 재사용합니다. 정확도 평가는 별도 질문으로 진행하세요.

검증
python work/test_v33.py
python work/test_worker32.py
python work/test_recovery32.py
python work/test_modes32.py
python work/test_features32.py dark
python work/test_docs32.py
python work/test_ui32.py
python work/test_guidance32.py
python work/test_extras32.py
python work/test_setup_v33.py

Windows 빌드
내장 C 검색 모듈은 빌드되어 있습니다. 재빌드하려면 Visual Studio x64 개발자 명령 프롬프트에서 work\build_search.cmd 를 실행하세요.
python work/package_v33.py
PowerShell에서 다음 명령으로 설치기를 빌드합니다.
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /reference:System.Windows.Forms.dll /resource:work\setup-v33.py,setup.py /win32icon:work\logo-v18.ico /out:MSS-AI-Studio-Setup-v33.exe work\Launcher-v33.cs

work/setup-v17.py와 work/Launcher-v17.cs는 설치기 생성용 이전 템플릿입니다. v33 빌드에는 package_v33.py가 v33 소스에서 생성하는 payload만 포함됩니다.

최신 변경
첫 채팅 표시를 화면이 열릴 때 처리합니다. 프로필과 채팅 상단을 정리했습니다. HTML, SVG, JSX 코드 블록의 결과 보기를 누르면 답변 안에 표시됩니다.
