# MSS AI Studio v33.11

Windows용 로컬 AI 앱입니다. 앱 소스는 `work/v33`에 있습니다.

- 실행하려면 Python 3.13에서 `python work/v33/desktop.py`를 실행하세요.
- 설치기를 빌드하려면 `python work/package_v33.py`를 실행하세요.
- 생성된 `work/setup-v33.11.py`는 Windows .NET Framework의 C# 컴파일러로 런처에 포함합니다.

```powershell
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /target:winexe "/win32icon:work/v33/studio.ico" "/resource:work/setup-v33.11.py,setup.py" "/out:MSS-AI-Studio-Setup-v33.11.exe" "work/Launcher-v33.11.cs"
```

설치 파일은 [v33.11 릴리스](https://github.com/red-clock1234/MSS-AI-STUDIO/releases/tag/v33.11)에서 받을 수 있습니다.
