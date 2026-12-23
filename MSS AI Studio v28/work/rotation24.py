def rotate_backups(dest, keep=3):
    import re, stat
    def linked(item):
        return item.is_symlink() or bool(getattr(item.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)

    with zipfile.ZipFile(io.BytesIO(base64.b64decode(PAYLOAD))) as files:
        allowed = set(files.namelist())
    directories = {p.as_posix() for name in allowed for p in Path(name).parents}
    def known_code(folder):
        for item in folder.iterdir():
            if linked(item):
                return False
            rel = item.relative_to(candidate).as_posix()
            if item.is_dir():
                if rel not in directories or not known_code(item):
                    return False
            elif not item.is_file() or rel not in allowed:
                return False
        return True

    verified = []
    for candidate in dest.glob("code-backup-*"):
        if not re.fullmatch(r"code-backup-[0-9]{8}-[0-9]{6}-[0-9]{6}", candidate.name):
            continue
        try:
            if (not linked(candidate) and candidate.is_dir() and candidate.resolve().parent == dest.resolve()
                    and (candidate/"app.py").is_file() and (candidate/"core.py").is_file()
                    and known_code(candidate)):
                verified.append(candidate)
        except OSError:
            continue
    for old in sorted(verified, key=lambda item:item.name, reverse=True)[max(1, keep):]:
        try:
            shutil.rmtree(old)
        except OSError:
            continue

