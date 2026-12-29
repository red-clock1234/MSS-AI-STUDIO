"""Local, user-triggered snapshots. The desktop process never evaluates reply code."""
import base64
import html
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import re
from functools import lru_cache

_render_slots=threading.BoundedSemaphore(2)
from knowledge import t

ASSETS=Path(__file__).parent/"preview_assets"

def browser():
    for key in ("ProgramFiles","ProgramFiles(x86)","LOCALAPPDATA"):
        if key not in os.environ:continue
        for rel in ("Google/Chrome/Application/chrome.exe","Microsoft/Edge/Application/msedge.exe"):
            exe=Path(os.environ[key])/rel
            if exe.is_file():return exe
    raise RuntimeError(t("미리보기에 Edge 또는 Chrome이 필요합니다.","Install Edge or Chrome for previews."))

def jsx(source,tsx=False):
    libraries=""
    for name in ("react","dom","babel"):
        script=(ASSETS/(name+".js")).read_text(encoding="utf8").replace("</script",r"<\/script")
        libraries+="<script>"+script+"\n</script>"
    payload=base64.b64encode(source.encode("utf8")).decode()
    return libraries+r"""<div id="root"></div><script>
const container = document.getElementById("root");
function report(err){container.innerText="JSX · "+String(err.message || err)}
window.addEventListener("error",e=>report(e.error || e));
try {
 const input = new TextDecoder().decode(Uint8Array.from(atob("PAYLOAD"), c=>c.charCodeAt(0)));
 const code = Babel.transform(input,{filename:"view.tsx",presets:PRESETS,plugins:["transform-modules-commonjs"],sourceType:"module"}).code;
 const mod={exports:{}};
 function local(name){
    if(name==="react")return React;
    if(name==="react-dom" || name==="react-dom/client")return ReactDOM;
    throw Error("Unavailable offline: "+name);
 }
 const component=code.match(/(?:function|class|const|let|var)\s+([A-Z]\w*)/);
 const fallback=component?component[1]:"null";
 for(const key of Object.keys(React))if(/^use[A-Z]/.test(key))window[key]=React[key];
 const main=new Function("React","ReactDOM","require","module","exports",
 code+
 "\nreturn exports.default || (typeof App !== 'undefined' ? App : "+fallback+");");
 const view=main(React,ReactDOM,local,mod,mod.exports);
 if(!/\.render\s*\(/.test(code)){
   let element=view ? (React.isValidElement(view)?view:React.createElement(view)):null;
   if(!element)element=new Function("React","return ("+Babel.transform(input,{presets:["react"]}).code.replace(/;\s*$/,"")+")")(React);
   ReactDOM.createRoot(container).render(element);
 }
} catch(err){report(err)}
</script>""".replace("PAYLOAD",payload).replace("PRESETS",'["react","typescript"]' if tsx else '["react"]')

def page(kind,source):
    if len(source)>200000:raise ValueError(t("미리볼 구간을 더 작게 나누세요.","Choose a smaller block."))
    scripts=kind in ("jsx","tsx")
    if not scripts:
        source=re.sub(r"(?is)<(?:meta|base)\b[^>]*>","",source)
    policy="default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'; object-src 'none'; connect-src 'none'; frame-src 'none'; worker-src 'none';"
    if scripts:policy+=" script-src 'unsafe-inline' 'unsafe-eval';"
    css="""body{font:16px/1.55 'Segoe UI',sans-serif;margin:18px;color:#142621;overflow-wrap:anywhere}
    pre{white-space:pre-wrap;padding:12px;background:#edf4f1} img,svg{max-width:100%;height:auto}
    table{border-collapse:collapse}td,th{padding:6px;border:1px solid #bbc9c6}"""
    if kind in ("html","jsx","tsx"):css="body{margin:0}"
    if kind=="svg":css+="body{margin:0}body>svg{display:block;width:100%;max-height:98vh}"
    inner=('<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="'+policy+
           '"><style>'+css+'</style><body>'+(jsx(source,kind=="tsx") if scripts else source))
    return ('<!DOCTYPE html><meta charset="utf-8"><style>*{border:0;margin:0}iframe{display:block;width:100vw;height:100vh}</style>'
            '<iframe sandbox="'+("allow-scripts" if scripts else "")+'" srcdoc="'+html.escape(inner,quote=True)+'"></iframe>')

def screenshot(kind,source,width=800,height=570):
    with _render_slots:
        return _snapshot(kind,source,width,height)

@lru_cache(maxsize=8)
def _snapshot(kind,source,width,height):
    exe=browser()
    with tempfile.TemporaryDirectory(prefix="mss-view-",ignore_cleanup_errors=True) as tmp:
        folder=Path(tmp)
        file=folder/"view.html"
        file.write_text(page(kind,source),encoding="utf8")
        output=folder/"view.png"
        args=[str(exe),"--headless=new","--disable-gpu","--disable-extensions","--no-first-run",
              "--disable-background-networking","--disable-sync","--no-default-browser-check","--disable-component-update",
              "--proxy-server=http://127.0.0.1:1","--proxy-bypass-list=<-loopback>","--host-resolver-rules=MAP * ~NOTFOUND",
              "--disable-features=msEdgeFirstRunExperience","--hide-scrollbars","--force-device-scale-factor=1",
              "--virtual-time-budget=1400","--user-data-dir="+str(folder/"session"),
              f"--window-size={width},{height}","--screenshot="+str(output),file.as_uri()]
        try:
            subprocess.run(args,cwd=tmp,timeout=28,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired:
            raise RuntimeError(t("미리보기 시간 초과","Preview timed out")) from None
        if not output.is_file():raise RuntimeError(t("미리보기를 만들지 못했습니다. Chrome 또는 Edge 설치를 확인하세요.","Preview failed. Check the browser installation."))
        return output.read_bytes()

