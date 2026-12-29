"""Registry search and user-selected MCP transports."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from urllib.parse import urlencode,urlsplit
from urllib.request import urlopen
import uuid
import zipfile
import app,mcp_secrets
import mcp_jobs
from knowledge import t

REGISTRY="https://registry.modelcontextprotocol.io/v0.1/servers"
WHEELS=Path(__file__).with_name("mcp_wheels")
PACKAGE=re.compile(r"(?:@[A-Za-z0-9._-]+/)?[A-Za-z0-9][A-Za-z0-9._-]*")
VERSION=re.compile(r"[0-9][A-Za-z0-9.+_-]*")
ENV_NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
HEADER_NAME=re.compile(r"[A-Za-z0-9_-]+")
SDK="1.26.0"
LOCK=threading.Lock()

def root():
    return app.ROOT/"mcp_runtime"

def enabled():
    import studio26
    return studio26.prefs().get("mcp_enabled",True) is not False

def search_registry(query,cursor=""):
    params={"limit":25,"version":"latest","search":query.strip()[:120]}
    if cursor:params["cursor"]=cursor
    with urlopen(REGISTRY+"?"+urlencode(params),timeout=18) as response:
        data=json.loads(response.read(4_000_001))
    return [entry["server"] for entry in data["servers"]],data.get("metadata",{}).get("nextCursor","")

def validate_url(value):
    u=urlsplit(value)
    if not u.hostname or u.username or u.password or u.fragment or u.query or not (
        u.scheme=="https" or u.scheme=="http" and u.hostname in ("127.0.0.1","localhost","::1")
    ):
        raise ValueError(t("HTTPS 또는 로컬 HTTP 주소를 사용하세요. 인증 정보는 별도 입력란에 넣으세요.",
                           "Use HTTPS or loopback HTTP. Enter credentials separately."))
    return value

def package_parts(registry,identifier,version=""):
    if not PACKAGE.fullmatch(identifier) or (registry=="pypi" and "@" in identifier):
        raise ValueError("Unsupported package name.")
    if version and not VERSION.fullmatch(version):raise ValueError("Unsupported package version.")
    return identifier+((("==" if registry=="pypi" else "@")+version) if version else "")

def fields(items,kind):
    result=[]
    for item in items or ():
        name=item.get("name","")
        if kind=="env" and not ENV_NAME.fullmatch(name) or kind=="header" and not HEADER_NAME.fullmatch(name):
            continue
        template=str(item.get("value",item.get("default","")) or "")
        result.append(dict(name=name,kind=kind,default=template,required=bool(item.get("isRequired")),
                           secret=bool(item.get("isSecret")),
                           description=str(item.get("description",""))[:160]))
    return result[:20]

def options(entry):
    name=entry.get("title") or entry.get("name") or "MCP"
    candidates=[]
    for remote in entry.get("remotes",[]) or ():
        transport=remote.get("type")
        try:
            if transport not in ("streamable-http","sse"):continue
            url=validate_url(remote.get("url",""))
        except ValueError:continue
        candidates.append((transport,dict(name=name,transport=transport,url=url),fields(remote.get("headers"),"header")))
    for package in entry.get("packages",[]) or ():
        registry=package.get("registryType")
        if registry not in ("npm","pypi") or package.get("transport",{}).get("type")!="stdio":continue
        identifier,version=package.get("identifier",""),package.get("version","")
        try:package_parts(registry,identifier,version)
        except ValueError:continue
        if package.get("runtimeArguments"):continue
        spec=dict(name=name,transport=registry,package=identifier,version=version,args=[])
        requirements=fields(package.get("environmentVariables"),"env")+fields(package.get("packageArguments"),"arg")
        candidates.append((f"{registry} · {identifier} {version}",spec,requirements))
    return candidates

def import_json(raw):
    data=json.loads(raw)
    if not isinstance(data,dict):raise ValueError("Expected an object with mcpServers.")
    data=data.get("mcpServers",data.get("servers",data))
    if not isinstance(data,dict) or not data or len(data)>40:raise ValueError("Expected 1–40 named MCP servers.")
    for name,info in data.items():
        if not isinstance(info,dict):raise ValueError("Each server must be a JSON object.")
        args=info.get("args",[])
        if not isinstance(args,list) or not all(isinstance(x,str) for x in args):raise ValueError("args must be a list of strings.")
        secrets={}
        for group in ("env","headers"):
            items=info.get(group,{})
            pattern=ENV_NAME if group=="env" else HEADER_NAME
            if not isinstance(items,dict) or not all(pattern.fullmatch(k) and isinstance(v,str) and "\r" not in v and "\n" not in v for k,v in items.items()):
                raise ValueError("Invalid environment variables or headers.")
            if items:secrets[group]=items
        spec=dict(name=name[:100])
        if "url" in info:
            kind=info.get("type","streamable-http")
            kind="streamable-http" if kind in ("http","streamableHttp") else kind
            if kind not in ("sse","streamable-http"):raise ValueError("Unsupported URL transport.")
            spec.update(transport=kind,url=validate_url(info["url"]))
        else:
            manager=Path(str(info.get("command",""))).stem.casefold()
            if manager not in ("npx","uvx"):
                raise ValueError(t("로컬 설정 파일은 npx 또는 uvx 실행 형식을 지원합니다.","Local config imports support npx and uvx."))
            args=list(args)
            if manager=="npx" and args and args[0] in ("-y","--yes"):args.pop(0)
            if not args:raise ValueError("Missing package name.")
            package=args.pop(0)
            split="@" if manager=="npx" else "=="
            name_part,_,version=package.removeprefix("@").partition(split)
            if package.startswith("@"):name_part="@"+name_part
            kind="npm" if manager=="npx" else "pypi"
            package_parts(kind,name_part,version)
            spec.update(transport=kind,package=name_part,version=version)
        if args:secrets["args"]=args
        yield spec,secrets

def store(profile,spec,secrets):
    key="local:"+uuid.uuid4().hex
    if secrets:mcp_secrets.write(profile["id"],key,secrets)
    profile.setdefault("mcp_servers",{})[key]=dict(spec,credential=bool(secrets))
    return key

def node_command():
    candidates=[shutil.which("node.exe"),Path(os.environ.get("ProgramFiles",r"C:\Program Files"))/"nodejs"/"node.exe",
                Path(os.environ.get("LOCALAPPDATA",""))/"Programs"/"nodejs"/"node.exe"]
    for item in candidates:
        if not item:continue
        node=Path(item)
        npm=node.parent/"node_modules"/"npm"/"bin"/"npm-cli.js"
        if node.is_file() and npm.is_file():return str(node),str(npm)
    raise FileNotFoundError(t("MCP 화면에서 Node.js/npm 준비를 선택하세요.","Select Set up Node.js/npm on the MCP page."))

def run(cmd,*,timeout=120,**kwargs):
    event=mcp_jobs.cancel_signal.get()
    settings=dict(text=True,encoding="utf8",errors="replace",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if event is None:return subprocess.run(cmd,timeout=timeout,check=True,capture_output=True,**settings,**kwargs)
    import time
    mcp_jobs.check()
    payload=kwargs.pop("input",None)
    with subprocess.Popen(cmd,stdin=subprocess.PIPE if payload is not None else None,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,**settings,**kwargs) as process:
        until=time.monotonic()+timeout
        try:
            while True:
                mcp_jobs.check()
                remaining=until-time.monotonic()
                if remaining<=0:raise subprocess.TimeoutExpired(cmd,timeout)
                try:
                    stdout,stderr=process.communicate(input=payload,timeout=min(.2,remaining))
                    outcome=subprocess.CompletedProcess(cmd,process.returncode,stdout,stderr)
                    outcome.check_returncode()
                    return outcome
                except subprocess.TimeoutExpired:
                    payload=None
        finally:
            if process.poll() is None:
                import app
                app.stop_process_tree(process)

def setup_node():
    winget=shutil.which("winget.exe")
    if not winget:raise FileNotFoundError(t("Windows 앱 설치 관리자(winget)가 필요합니다.","Windows App Installer (winget) is required."))
    run([winget,"install","--id","OpenJS.NodeJS.LTS","--exact","--source","winget",
         "--accept-source-agreements","--accept-package-agreements"],timeout=360)
    return node_command()

def prepare_sdk():
    destination=root()/("sdk-"+SDK)
    with LOCK:
        if (destination/"mcp"/"__init__.py").exists():return destination
        root().mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root()) as temp:
            staging=Path(temp)/"sdk"
            run([sys.executable,"-I","-m","pip","--isolated","install","--disable-pip-version-check",
                 "--no-index","--only-binary=:all:","--find-links",str(WHEELS),"--target",str(staging),"mcp=="+SDK],timeout=180)
            staging.rename(destination)
    return destination

def uv_exe():
    path=root()/"uv.exe"
    with LOCK:
        if not path.exists():
            root().mkdir(exist_ok=True)
            with zipfile.ZipFile(next(WHEELS.glob("uv-*.whl"))) as wheel:
                entry=next(name for name in wheel.namelist() if name.endswith("/scripts/uv.exe"))
                tmp=path.with_suffix(".part")
                tmp.write_bytes(wheel.read(entry))
                tmp.replace(path)
    return str(path)

def npm_available():
    try:node_command();return True
    except FileNotFoundError:return False

def npm_package(identity,identifier,target):
    if not npm_available():setup_node()
    node,npm=node_command()
    target.mkdir(parents=True,exist_ok=True)
    module=target/"node_modules"/identifier
    metadata=module/"package.json"
    if not metadata.is_file():
        run([node,npm,"install","--ignore-scripts","--no-audit","--no-fund","--prefix",
             str(target),identity],timeout=240)
    data=json.loads(metadata.read_text(encoding="utf8"))
    bins=data.get("bin")
    name=identifier.rsplit("/",1)[-1]
    file=bins if isinstance(bins,str) else (bins.get(name) or next(iter(bins.values()))) if bins else None
    if not file:raise ValueError("This npm package does not expose an executable.")
    entry=(module/file).resolve()
    if not entry.is_relative_to(module.resolve()) or not entry.is_file():raise ValueError("Invalid npm executable path.")
    return node,str(entry)

class Client:
    def __init__(self,profile,key,spec):
        self.profile,self.key,self.spec=profile,key,spec
        self.url=spec.get("url",key)

    def operation(self,method,name="",arguments=None):
        if not enabled():raise ValueError(t("MCP가 꺼져 있습니다.","MCP is turned off."))
        secret=mcp_secrets.read(self.profile,self.key) if self.spec.get("credential") else {}
        kind=self.spec["transport"]
        params={"transport":kind,"url":self.url,"headers":secret.get("headers",{}),"env":secret.get("env",{}),
                "op":method,"name":name,"arguments":arguments or {}}
        args=secret.get("args",self.spec.get("args",[]))
        if kind in ("npm","pypi"):
            identifier=self.spec["package"]
            pkg=package_parts(kind,identifier,self.spec.get("version",""))
            if kind=="npm":
                if len(self.key)!=38 or not re.fullmatch(r"local:[0-9a-f]{32}",self.key):raise ValueError("Invalid MCP installation ID.")
                cmd=npm_package(pkg,identifier,root()/self.key.split(":")[1])
                params["command"]=[*cmd,*args]
            else:params["command"]=[uv_exe(),"tool","run","--from",pkg,"--",identifier,*args]
        else:validate_url(self.url)
        env={**os.environ,"UV_CACHE_DIR":str(root()/"uv-cache"),"PYTHONIOENCODING":"utf-8"}
        sdk=prepare_sdk()
        output=run([sys.executable,"-I",str(Path(__file__).with_name("mcp_sdk_worker.py")),str(sdk)],
                   input=json.dumps(params,ensure_ascii=False),env=env,timeout=260)
        result=json.loads(output.stdout)
        if not result["ok"]:raise ValueError(result["error"])
        return result["data"]

    def connect(self):return self.operation("list")

    def call(self,name,args):return self.operation("call",name,args)

def inspector(url):
    validate_url(url)
    node,entry=npm_package("@modelcontextprotocol/inspector@2.21.0","@modelcontextprotocol/inspector",root()/"inspector")
    result=run([node,entry,"--cli",url,"--transport","http","--method","tools/list"],timeout=90)
    return result.stdout.strip()[:12000]

