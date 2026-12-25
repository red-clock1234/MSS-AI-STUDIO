def previous_install():
    # Read the desktop shortcut without running its target.
    if sys.platform != "win32":
        return None
    try:
        command = r"""
        [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
        $link = Join-Path ([Environment]::GetFolderPath('Desktop')) 'MSS AI Studio.lnk'
        if (Test-Path -LiteralPath $link -PathType Leaf) {
            $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
            $shortcut.Arguments
        }
        """
        result = subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],
                     capture_output=True,timeout=6,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        script = Path(result.stdout.decode('utf-8-sig').strip().strip('"'))
        if (script.name.lower() == "desktop.py" and script.is_absolute() and script.drive.endswith(":")
                and all((script.parent / name).is_file() for name in ("desktop.py","app.py","core.py","profile_app.py"))):
            return script.parent.resolve()
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def in_use(folder):
    path = folder / ".desktop.lock"
    if sys.platform != "win32" or not path.is_file():
        return False
    import msvcrt
    try:
        with path.open('r+b') as f:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        return False
    except OSError:
        return True


def update_install():
    target_path = os.environ.pop("MSSAI_UPDATE_DIR", "")
    if not target_path:
        return None
    folder = Path(target_path)
    if folder.is_absolute() and all((folder / name).is_file() for name in ("desktop.py", "app.py", "core.py")):
        return folder.resolve()
    raise ValueError("The original MSS AI Studio installation folder could not be found.")


try:
    previous = update_install() or previous_install()
except (OSError, ValueError) as error:
    messagebox.showerror("MSS AI Studio", str(error), parent=root)
    root.destroy()
    raise SystemExit(1)
target = tk.StringVar(value=str(previous or Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MSSAIStudio"))
