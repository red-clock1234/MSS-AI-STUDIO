MSS AI Studio v30

앱 소스는 work/v30에 있습니다. Python 3.13과 Tk를 사용해 python work/v30/desktop.py 로 실행할 수 있습니다.
모델과 CUDA 환경은 별도로 다운로드합니다. 추천 모델별 근거 및 운영 체크리스트는 work/v30/models-guide.html 에 있습니다.
기존 폴더 업데이트는 프로그램 종료 후 설치기에서 기존 설치 폴더를 선택합니다.
패키지는 개인 데이터, 사용자 모델, 학습 어댑터를 포함하지 않습니다.

설정과 데이터
설정에서 항상 웹 검색과 항상 추론을 켜거나 끈 뒤 적용을 누릅니다. 웹 검색을 켜면 질문이 Bing으로 전송됩니다.
채팅창에서 변경한 값은 다른 채팅을 열면 설정의 기본값으로 돌아갑니다. 추론 지원 여부는 모델에 따라 다릅니다.
학습 정보에서 모델별 폴더를 선택할 수 있습니다. 처음 선택한 폴더에는 기존 자료를 복사하며 이후에는 해당 경로의 자료를 사용합니다.
기본 폴더로 복귀하면 원래 자료를 다시 표시합니다. 경로 사이에 변경분을 자동 동기화하지 않습니다.
직접 학습의 결과는 어댑터로 저장됩니다. 채팅에서 학습 가중치를 쓰려면 GGUF 내보내기 후 해당 모델로 전환하세요.
학습 직후 예시 출력은 학습 데이터 일부를 재사용합니다. 정확도 평가는 별도 질문으로 진행하세요.

검증
python work/test_v30.py
python work/test_worker30.py
python work/test_recovery30.py
python work/test_modes30.py
python work/test_features30.py dark
python work/test_docs30.py
python work/test_ui30.py
python work/test_setup_v30.py

Windows 빌드
내장 C 검색 모듈은 빌드되어 있습니다. 재빌드하려면 Visual Studio x64 개발자 명령 프롬프트에서 work\build_search.cmd 를 실행하세요.
python work/package_v30.py
PowerShell에서 다음 명령으로 설치기를 빌드합니다.
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /reference:System.Windows.Forms.dll /resource:work\setup-v30.py,setup.py /win32icon:work\logo-v18.ico /out:MSS-AI-Studio-Setup-v30.exe work\Launcher-v30.cs

work/setup-v17.py와 work/Launcher-v17.cs는 설치기 생성용 이전 템플릿입니다. v30 빌드에는 package_v30.py가 v30 소스에서 생성하는 payload만 포함됩니다.
