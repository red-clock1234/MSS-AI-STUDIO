MSS AI Studio v24

앱 소스는 work/v24에 있습니다. Python 3.13과 Tk를 사용해 python work/v24/desktop.py 로 실행할 수 있습니다.
모델과 CUDA 환경은 별도로 다운로드합니다. 추천 모델별 근거 및 운영 체크리스트는 work/v24/models-guide.html 에 있습니다.
기존 폴더 업데이트는 프로그램 종료 후 설치기에서 기존 설치 폴더를 선택합니다.
패키지는 개인 데이터, 사용자 모델, 학습 어댑터를 포함하지 않습니다.

검증
python work/test_v24.py
python work/test_worker24.py
python work/test_setup_v24.py

Windows 빌드
python work/package_v24.py
PowerShell에서 다음 명령으로 설치기를 빌드합니다.
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /reference:System.Windows.Forms.dll /resource:work\setup-v24.py,setup.py /win32icon:work\logo-v18.ico /out:MSS-AI-Studio-Setup-v24.exe work\Launcher-v24.cs

work/setup-v17.py와 work/Launcher-v17.cs는 설치기 생성용 이전 템플릿입니다. v24 빌드에는 package_v24.py가 v24 소스에서 생성하는 payload만 포함됩니다.
