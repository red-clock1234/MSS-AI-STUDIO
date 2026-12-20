import base64, io, os, subprocess, zipfile
from pathlib import Path

root=Path(__file__).resolve().parent
out=root/"build"
out.mkdir(exist_ok=True)
buf=io.BytesIO()
with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
    for name in ["app.py","core.py","profile_app.py","desktop.py","train_lora.py","export_gguf.py","index.html"]:
        z.write(root/name,name)
template=(root/"installer_template.pyw").read_text(encoding="utf-8")
payload=out/"MSS-Installer.pyw"
payload.write_text(template.replace("__PAYLOAD__",base64.b64encode(buf.getvalue()).decode()),encoding="utf-8")
csc=Path(os.environ["WINDIR"])/"Microsoft.NET"/"Framework64"/"v4.0.30319"/"csc.exe"
subprocess.run([str(csc),"/nologo","/codepage:65001","/target:winexe","/reference:System.Windows.Forms.dll",
                "/out:"+str(out/"MSS-AI-Studio-Setup.exe"),"/resource:"+str(payload)+",MyAIInstaller",
                str(root/"Launcher.cs")],check=True)
