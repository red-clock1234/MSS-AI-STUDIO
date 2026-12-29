"""User-managed MCP connections and local text skills."""
from functools import partial
import json
import threading
from pathlib import Path
import polish
import skill_mentions
import design
import tkinter as tk
from tkinter import ttk,filedialog
from urllib import request,error,parse
import webbrowser

from inline import Panel, Switch, Messages, askstring
from knowledge import t
from mcp_catalog import SERVICES,DISCOVERY,BY_URL,POPULAR
import mcp_auth
import mcp_jobs
import mcp_runtime
import mcp_secrets
import time

class Direct(request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

NOTION_URL="https://mcp.notion.com/mcp"
NOTION_PROTOCOL="2026-07-28"
CLIENT_INFO={"name":"MSS AI Studio","version":"33.20"}
_refresh_locks={}
_refresh_guard=threading.Lock()


class Client:
    def __init__(self,url,key=""):
        u=parse.urlsplit(url)
        if not u.hostname or u.username or u.fragment or not (u.scheme=="https" or
                (u.scheme=="http" and u.hostname in ("localhost","127.0.0.1","::1"))):
            raise ValueError(t("HTTPS 또는 localhost 주소를 입력하세요.","Use HTTPS or localhost."))
        self.url=url
        self.headers={"Accept":"application/json, text/event-stream","Content-Type":"application/json"}
        if key and url=="https://mcp.context7.com/mcp":
            self.headers["CONTEXT7_API_KEY"]=key
        elif key:
            self.headers["Authorization"]="Bearer "+key
        self.seq=0
        self.stateless=False
        self.rpc_lock=threading.RLock()
        self.http=request.build_opener(Direct())

    def rpc(self,method,params,notify=False):
        with self.rpc_lock:
            return self.request(method,params,notify)

    def request(self,method,params,notify=False):
        mcp_jobs.check()
        self.seq+=1
        headers=dict(self.headers)
        if self.stateless:
            headers.update({"MCP-Protocol-Version":NOTION_PROTOCOL,"Mcp-Method":method})
            if method=="tools/call":headers["Mcp-Name"]=params["name"]
            params=dict(params,_meta={"io.modelcontextprotocol/protocolVersion":NOTION_PROTOCOL,
                                     "io.modelcontextprotocol/clientCapabilities":{},
                                     "io.modelcontextprotocol/clientInfo":CLIENT_INFO})
        msg=dict(jsonrpc="2.0",method=method,params=params)
        if not notify:
            msg["id"]=self.seq
        req=request.Request(self.url,json.dumps(msg).encode(),headers)
        with self.http.open(req,timeout=20) as response:
            mcp_jobs.check()
            if method=="initialize" and response.headers.get("Mcp-Session-Id"):
                self.headers["Mcp-Session-Id"]=response.headers["Mcp-Session-Id"]
            if notify:
                return None
            for packet in self.messages(response):
                if not isinstance(packet,dict) or packet.get("id")!=self.seq:
                    continue
                if "error" in packet:
                    raise ValueError(packet["error"].get("message","MCP error"))
                return packet["result"]
            raise ValueError("MCP response missing or too large")

    @staticmethod
    def messages(response):
        budget=2_000_000
        if response.headers.get_content_type()!="text/event-stream":
            raw=response.read(budget+1)
            if len(raw)<=budget:
                yield json.loads(raw)
            return
        event=[]
        while budget>0:
            mcp_jobs.check()
            line=response.readline(budget+1)
            if not line:
                break
            budget-=len(line)
            if line.startswith(b"data:"):
                event.append(line[5:].strip())
            if not line.strip() and event:
                yield json.loads(b"\n".join(event))
                event=[]

    def connect(self):
        with self.rpc_lock:
            self.headers.pop("Mcp-Session-Id",None)
            self.headers.pop("MCP-Protocol-Version",None)
            self.stateless=self.url==NOTION_URL
            if self.stateless:
                try:return self.list_tools()
                except error.HTTPError as problem:
                    if problem.code not in (400,404,405,406,415,422):raise
                    problem.close()
                    self.stateless=False
            reply=self.rpc("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo=CLIENT_INFO))
            self.headers["MCP-Protocol-Version"]=reply["protocolVersion"]
            self.rpc("notifications/initialized",{},True)
            return self.list_tools()

    def list_tools(self):
        items={}
        params={}
        for _ in range(20):
            page=self.rpc("tools/list",params)
            items.update({tool["name"]:tool for tool in page["tools"]})
            if not page.get("nextCursor"):
                break
            params={"cursor":page["nextCursor"]}
        return items

    def login(self,client_id,client_secret,alive):
        try:
            return self.connect()
        except error.HTTPError as response:
            if response.code!=401:
                raise
            challenge=response.headers.get("WWW-Authenticate","")
            response.close()
        return self.authorize(challenge,client_id,client_secret,alive)

    def authorize(self,challenge,client_id,client_secret,alive):
        mcp_jobs.check()
        prior=self.session if isinstance(self,RememberedClient) else {}
        result=mcp_auth.authorize(self.http,self.url,challenge,client_id,client_secret,alive,record=True)
        mcp_jobs.check()
        if (result.get("client_id") and result.get("client_id")==prior.get("client_id")
                and not result.get("refresh_token") and prior.get("refresh_token")):
            result["refresh_token"]=prior["refresh_token"]
        self.session=result
        if isinstance(self,RememberedClient):self.save_session()
        self.headers.pop("Mcp-Session-Id",None)
        self.headers["Authorization"]="Bearer "+self.session["token"]
        return self.connect()

    def call(self,name,args):
        result=self.rpc("tools/call",dict(name=name,arguments=args))
        texts=[str(x.get("text","")) for x in result.get("content",[]) if x.get("type")=="text"]
        value="\n".join(texts) or json.dumps(result.get("structuredContent",result),ensure_ascii=False,indent=2)
        if result.get("isError"):
            raise ValueError(value[:500])
        return value

class RememberedClient(Client):
    def __init__(self,profile_id,url,key="",remember=True):
        super().__init__(url,key)
        self.profile_id=profile_id
        self.explicit_key=key
        self.remember=remember
        self.session={} if key else mcp_secrets.read(profile_id,url)
        self.use_token(self.session.get("token") or key)

    def use_token(self,token):
        header="CONTEXT7_API_KEY" if self.url=="https://mcp.context7.com/mcp" and self.session.get("auth")!="oauth" else "Authorization"
        if token:self.headers[header]=token if header=="CONTEXT7_API_KEY" else "Bearer "+token

    def save_session(self):
        if self.remember and self.session:mcp_secrets.write(self.profile_id,self.url,self.session)

    def renew(self):
        key=self.profile_id,self.url
        with _refresh_guard:lock=_refresh_locks.setdefault(key,threading.Lock())
        with lock:
            mcp_jobs.check()
            latest=mcp_secrets.read(*key) if self.remember else self.session
            if self.remember and not latest.get("refresh_token"):
                raise mcp_auth.Reauthorize()
            if latest and latest.get("refresh_token")!=self.session.get("refresh_token"):
                self.session=latest
            else:
                try:self.session=mcp_auth.refresh(self.http,self.session)
                except mcp_auth.Reauthorize:
                    self.session={}
                    if self.remember:mcp_secrets.write(*key,{})
                    raise
                self.save_session()
            self.use_token(self.session["token"])

    def connect(self):
        expires=self.session.get("expires_at")
        if self.session.get("refresh_token") and expires and expires<time.time()+30:
            try:self.renew()
            except (error.HTTPError,mcp_auth.Reauthorize):
                # Let login handle reauthorization after the server challenge.
                pass
        return super().connect()

    def login(self,client_id="",client_secret="",alive=None,*,interactive=True,progress=None):
        if self.url in mcp_auth.GOOGLE_SCOPES and not self.session.get("token"):
            if not interactive:raise mcp_auth.Reauthorize()
            if progress:progress()
            return self.authorize("",client_id,client_secret,alive)
        try:
            tools=self.connect()
            if self.url in mcp_auth.GOOGLE_SCOPES and not self.session.get("token"):
                if not interactive:raise mcp_auth.Reauthorize()
                if progress:progress()
                return self.authorize("",client_id,client_secret,alive)
        except error.HTTPError as failure:
            if failure.code!=401 or self.explicit_key:raise
            challenge=failure.headers.get("WWW-Authenticate","")
            failure.close()
            if self.session.get("refresh_token"):
                try:
                    self.renew()
                    return super().connect()
                except (error.HTTPError,ValueError):
                    if not interactive:raise mcp_auth.Reauthorize() from None
            if not interactive:raise mcp_auth.Reauthorize()
            self.headers.pop("Authorization",None)
            self.headers.pop("Mcp-Session-Id",None)
            if progress:progress()
            tools=self.authorize(challenge,client_id,client_secret,alive)
        if self.explicit_key:self.session={"token":self.explicit_key,"auth":"token"}
        mcp_jobs.check()
        self.save_session()
        return tools

    def call(self,name,args):
        with self.rpc_lock:
            try:return super().call(name,args)
            except error.HTTPError as failure:
                if failure.code!=401 or not self.session.get("refresh_token"):raise
                failure.close()
            self.renew()
            super().connect()
            return super().call(name,args)

def connected(s,profile,key,client,tools):
    s.__dict__.setdefault("mcp_sessions",{})[profile["id"],key]=(client,tools)
    registry=profile.setdefault("mcp_connected",[])
    if key not in registry:registry.append(key)

def remembered_client(profile_id,address):
    try:return RememberedClient(profile_id,address)
    except PermissionError:
        # Public MCP servers do not require Credential Manager access.
        provider=BY_URL.get(address)
        if (provider and provider.auth=="none") or address.startswith(("http://localhost:","http://127.0.0.1:")):
            return Client(address)
        raise


EXAMPLES = {
    "회의 요약": ("회의 내용에서 결정 사항, 남은 쟁점, 다음 할 일을 구분해 써 주세요. 담당자나 기한은 원문에 있을 때만 적으세요.","Summarize meetings under Decisions, Open questions, and Next steps. Include owners and dates only if stated."),
    "코드 리뷰": ("영향이 큰 문제부터 적고 코드에서 근거를 인용하세요. 각 문제의 영향과 최소 수정 방법을 한 줄씩 제시하세요.","Start with the highest-impact issue, cite the relevant code, and give its impact and a minimal fix."),
    "문서에서 답 찾기": ("첨부 자료에 근거해 답하고, 관련 문서와 표의 행 또는 절을 알려 주세요. 확인할 수 없는 내용은 확인할 수 없다고 써 주세요.","Answer from the attached evidence and name the relevant document and row or section. Flag unsupported claims."),
    "글 다듬기": ("원래 의미와 고유 명사를 보존하세요. 반복된 표현을 줄인 수정본을 먼저 제시하고 핵심 변경점을 짧게 적으세요.","Preserve the original meaning and proper nouns. Give the edited text first, then summarize the key changes."),
    "학습 도우미": ("개념을 쉬운 말로 설명하고 짧은 예를 하나 드세요. 마지막에 이해를 확인하는 질문을 하나 하세요.","Explain the concept plainly, give one short example, then ask one question to check understanding."),
}

def line(parent):
    frame=ttk.Frame(parent)
    frame.pack(fill="x",pady=4)
    return frame

def editor(parent,height,expand=True):
    import studio_ui as ui
    area=tk.Text(parent,height=height,wrap="word",font=design.typeface(14),undo=True,relief="flat",bd=0,padx=12,pady=10,
                 bg=ui.SIDE,fg=ui.INK,insertbackground=ui.INK,highlightthickness=1,highlightbackground=ui.BORDER,highlightcolor=ui.MINT)
    area.pack(fill="both",expand=expand,pady=3)
    return area

def folders(s,win,owner,key,selected,refresh,defaults=None,*,stacked=False):
    names=s.profile.setdefault(key,[])
    fixed=defaults or {}
    selected_filter=tk.StringVar()
    row=line(win)
    choice=ttk.Combobox(row,textvariable=selected_filter,state="readonly",width=18)
    choice.pack(side="top" if stacked else "left",fill="x",expand=True,pady=(0,4) if stacked else 0)
    all_label=t("모든 폴더","All folders")
    def display():
        choice["values"]=[all_label,*fixed.values(),*names]
    display()
    choice.current(0)
    def current():
        value=selected_filter.get()
        return next((key for key,label in fixed.items() if value==label),value) if value!=all_label else ""
    def change(*_):
        refresh()
    choice.bind("<<ComboboxSelected>>",change)
    def add():
        name=askstring(t("새 폴더","New folder"),t("폴더 이름","Folder name"),parent=win)
        if not name:
            return
        name=name.strip()
        if not name or name in (all_label,*fixed.values(),*fixed,*names):
            return
        names.append(name)
        s.savehistory()
        display()
        refresh()
    def move():
        item=selected()
        if not item:
            return
        if not names:
            Messages.showinfo("MSS AI Studio",t("먼저 새 폴더를 만드세요.","Create a folder first."),parent=win)
            return
        picker=Panel(s.root,t("폴더로 이동","Move to folder"),"460x200")
        unset=t("분류 해제","Use default folder")
        target=ttk.Combobox(picker,values=[unset,*names],state="readonly")
        target.pack(fill="x",pady=12)
        target.set(owner.get(item) if owner.get(item) in names else unset)
        def save():
            if target.get()==unset:
                owner.pop(item,None)
            else:
                owner[item]=target.get()
            s.savehistory()
            picker.destroy()
            refresh()
        ttk.Button(picker,text=t("이동","Move"),command=save,style="Accent.TButton").pack(anchor="e")
    ttk.Button(row,text=t("＋ 폴더","＋ Folder"),command=add).pack(side="left",padx=4)
    ttk.Button(row,text=t("폴더로 이동","Move to folder"),command=move).pack(side="left")
    return current

def mcp(s,address="",*,manage=True,embedded=False,auto=False):
    if not mcp_runtime.enabled():
        s.notify(t("MCP가 꺼져 있습니다.","MCP is turned off."))
        return
    if address in s.profile.get("mcp_servers",{}):
        return saved_connection(s,address,manage=manage,embedded=embedded)
    if embedded:
        parent=s.pages["mcp"]
        back=line(parent)
        ttk.Button(back,text=t("‹  연결 목록","‹  All connections"),style="Quiet.TButton",command=lambda:s.show_page("mcp",refresh=True)).pack(side="left")
        viewport,win=__import__("studio_ui").scroll_area(parent)
    else:win=Panel(s.root,t("MCP 연결","MCP connections"),"800x600")
    status=tk.StringVar(value=t("서비스를 고르면 주소가 입력됩니다.","Choose a service to fill its address."))
    profile=s.profile
    endpoints=[url for url in profile.get("mcp_urls",[]) if url not in BY_URL]
    assignment=profile.setdefault("mcp_groups",{})
    cached=s.__dict__.setdefault("mcp_sessions",{})
    state={}
    closed=threading.Event()
    win.bind("<Destroy>",lambda event:closed.set() if event.widget==win else None,add="+")
    endpoints_by_label={}
    def selected():
        return endpoint.get().strip()
    def refresh():
        active=current()
        endpoints_by_label.clear()
        for service in SERVICES:
            if not active or assignment.get(service.url,service.group)==active:
                endpoints_by_label[service.name]=service.url
        for url in endpoints:
            if not active or assignment.get(url,"")==active:
                endpoints_by_label[url]=url
        catalog.configure(values=list(endpoints_by_label))
        chosen=next((name for name,url in endpoints_by_label.items() if url==selected()),"")
        catalog.set(chosen)
        mark.change(chosen)
    current=folders(s,win,assignment,"mcp_folders",selected,refresh,
                    {"work":t("업무","Work"),"dev":t("개발","Development"),"reference":t("자료 검색","Reference")})
    top=line(win)
    catalog=ttk.Combobox(top,state="readonly",width=23)
    catalog.pack(side="left",padx=(0,6))
    endpoint=ttk.Entry(top)
    endpoint.pack(side="left",fill="x",expand=True)
    info=tk.StringVar(value=t("직접 연결하려면 Streamable HTTP 주소를 입력하세요.","Enter a Streamable HTTP address to add a server."))
    desc=line(win)
    mark=polish.badge(desc,"")
    ttk.Label(desc,textvariable=info,wraplength=410).pack(side="left")
    def guide():
        provider=BY_URL.get(selected())
        if provider:
            webbrowser.open(provider.guide)
    ttk.Button(desc,text=t("연결 안내 ↗","Setup guide ↗"),command=guide,style="Quiet.TButton").pack(side="right")
    credentials=line(win)
    token=ttk.Entry(credentials,show="•",width=17)
    token.pack(side="left")
    ttk.Label(credentials,text=t(" 토큰 / API 키"," Token / API key")).pack(side="left")
    remember=tk.BooleanVar(value=True)
    ttk.Checkbutton(credentials,text=t("자격 증명 저장","Save credential"),variable=remember).pack(side="left",padx=6)
    advanced=ttk.Frame(win)
    client_id=ttk.Entry(advanced,width=23)
    client_secret=ttk.Entry(advanced,show="•",width=23)
    for field,label in ((client_id,"Client ID"),(client_secret,"Client Secret")):
        ttk.Label(advanced,text=label).pack(side="left",padx=5)
        field.pack(side="left")
    def more():
        if advanced.winfo_manager():
            advanced.pack_forget()
        else:
            advanced.pack(fill="x",pady=3,after=credentials)
    ttk.Button(credentials,text="OAuth ID…",command=more).pack(side="left",padx=5)

    ttk.Label(win,textvariable=status,wraplength=670).pack(anchor="w")
    tools=ttk.Combobox(win,state="readonly")
    tools.pack(fill="x")
    schema=tk.StringVar()
    ttk.Label(win,textvariable=schema,wraplength=670).pack(anchor="w")
    simple=ttk.Frame(win)
    fields={}
    args=editor(win,2,False)
    bar=line(win)
    result=editor(win,5)
    def config_tools(client,items):
        state.update(client=client,items=items)
        tools.configure(values=list(items))
        if items:
            tools.current(0)
            select_tool()
        status.set(t(f"연결됨 · 도구 {len(items)}개",f"Connected · {len(items)} tools"))
    def reset(clear_token=True):
        state.clear()
        if clear_token:
            for field in (token,client_id,client_secret):
                field.delete(0,"end")
        simple.pack_forget()
        fields.clear()
        tools.set("")
        tools.configure(values=[])
        result.delete("1.0","end")
        args.delete("1.0","end")
        schema.set("")
    def pick(*_):
        address=endpoints_by_label.get(catalog.get())
        if not address:
            return
        reset()
        endpoint.delete(0,"end")
        endpoint.insert(0,address)
        provider=BY_URL.get(address)
        mark.change(provider.name if provider else "")
        if provider:
            auth=t(" · 브라우저 로그인"," · Browser sign-in") if provider.auth=="oauth" else ""
            info.set(t(provider.ko,provider.en)+auth)
        cache=cached.get((profile["id"],address))
        if cache:
            config_tools(*cache)
        else:
            status.set(t("연결을 눌러 도구를 가져오세요.","Connect to load tools."))
    catalog.bind("<<ComboboxSelected>>",pick)
    def edited(*_):
        if state.get("client") and state["client"].url!=selected():
            reset()
        refresh()
    endpoint.bind("<FocusOut>",edited)
    def run(job,done):
        def finish(ok,value):
            if not win.winfo_exists():return
            if ok:done(value)
            else:status.set(str(value)[:280])
        return mcp_jobs.submit(s,job,finish,win)
    def connect():
        if getattr(s,"mcp_job",None):return
        url=selected()
        provider=BY_URL.get(url)
        entered=token.get().strip()
        app_id,secret=client_id.get().strip(),client_secret.get().strip()
        try:
            if entered:
                client=RememberedClient(profile["id"],url,entered,remember.get())
            else:
                try:client=RememberedClient(profile["id"],url,remember=remember.get())
                except PermissionError:
                    if provider and provider.auth=="oauth":raise
                    client=Client(url)
            if provider and provider.auth=="token" and not entered and not getattr(client,"session",{}).get("token"):
                status.set(t("이 서비스는 개인 액세스 토큰이 필요합니다.","This service requires a personal access token."))
                token.focus_set()
                return
        except (OSError,ValueError) as failure:
            status.set(str(failure))
            return
        reset()
        status.set(t("1 · 서버 연결 중…","1 · Connecting to server…"))
        def ready(items):
            if selected()!=url:
                return
            if not mcp_runtime.enabled():return
            connected(s,profile,url,client,items)
            if url not in BY_URL and url not in endpoints and not parse.urlsplit(url).query:
                endpoints.append(url)
            profile["mcp_urls"]=endpoints
            s.savehistory()
            refresh()
            config_tools(client,items)
            status.set(t(f"연결 완료 · 도구 {len(items)}개 사용 가능",f"Connected · {len(items)} tools available"))
            def activate():
                profile["active_mcp"]=url
                s.savehistory()
                show_active(s)
                win.destroy()
                s.show_page("chat")
            use_chat.configure(command=activate,state="normal")
            if not manage:
                s.notify(t("연결 완료 · 채팅에 자연어로 요청하세요.","Connected · Ask in chat using natural language."))
        def job():
            if not mcp_runtime.enabled():return {}
            progress=lambda:s.events.put(("mcp_progress",(win,status,t("2 · 브라우저에서 로그인하세요.","2 · Sign in with your browser."))))
            signal=mcp_jobs.cancel_signal.get()
            alive=lambda:not (closed.is_set() or signal.is_set())
            if isinstance(client,RememberedClient):
                return client.login(app_id,secret,alive,progress=progress)
            return client.login(app_id,secret,alive)
        run(job,ready)
    ttk.Button(credentials,text=t("연결","Connect"),command=connect,style="Accent.TButton").pack(side="right")
    def disconnect():
        cached.pop((profile["id"],selected()),None)
        profile["mcp_connected"]=[key for key in profile.get("mcp_connected",[]) if key!=selected()]
        s.savehistory()
        try:mcp_secrets.write(profile["id"],selected(),{})
        except OSError as failure:status.set(str(failure));return
        reset()
        status.set(t("연결 해제됨","Disconnected"))
    def forget():
        url=selected()
        if url in endpoints:
            disconnect()
            endpoints.remove(url)
            assignment.pop(url,None)
            for room in [profile,*profile.get("chat_archive",[])]:
                if room.get("active_mcp")==url:room["active_mcp"]=""
            show_active(s)
            profile["mcp_urls"]=endpoints
            s.savehistory()
            endpoint.delete(0,"end")
            refresh()
    def select_tool(*_):
        if not manage:insert_button.configure(state="disabled")
        item=state.get("items",{}).get(tools.get())
        if item is None:
            return
        props=item.get("inputSchema",{})
        description=str(item.get("description","")).splitlines()
        schema.set(description[0][:155] if description else "")
        args.delete("1.0","end")
        required=props.get("required",[])
        args.insert("1.0",json.dumps({key:None for key in required},ensure_ascii=False))
        result.delete("1.0","end")
        properties=props.get("properties",{})
        fields.clear()
        simple.pack_forget()
        for child in simple.winfo_children():child.destroy()
        def raw():
            payload={k:v.get() for k,v in fields.items() if v.get()}
            for k in required:payload.setdefault(k,None)
            fields.clear()
            simple.pack_forget()
            args.pack(fill="x",pady=3,before=bar)
            args.delete("1.0","end")
            args.insert("1.0",json.dumps(payload,ensure_ascii=False))
            result.delete("1.0","end")
            result.insert("1.0",json.dumps(props,ensure_ascii=False,indent=2))
            state.pop("output",None)
        names=required or list(properties)[:1]
        easy=not manage and not s.expert and len(names)<=4 and all(
            isinstance(properties.get(k),dict) and properties[k].get("type")=="string" for k in names)
        if easy:
            args.pack_forget()
            simple.pack(fill="x",before=bar,pady=4)
            for k in names:
                row=line(simple)
                label=properties[k].get("title") or k
                ttk.Label(row,text=str(label)[:26]+(" *" if k in required else "")).pack(side="left",padx=4)
                field=fields[k]=ttk.Entry(row)
                field.pack(fill="x",expand=True,side="left")
            if names:
                result.insert("1.0","\n\n".join(k+"  ·  "+str(properties[k].get("description",""))[:260] for k in names))
            else:
                result.insert("1.0",t("입력 없이 실행할 수 있는 도구입니다.","This tool needs no input."))
            ttk.Button(simple,text=t("고급 입력 · JSON","Advanced input · JSON"),command=raw,style="Quiet.TButton").pack(anchor="e")
        else:raw()
        state.pop("output",None)
    tools.bind("<<ComboboxSelected>>",select_tool)
    def execute():
        if not mcp_runtime.enabled():return
        client=state.get("client")
        name=tools.get()
        if s.busy or not client or selected()!=client.url or not name:
            status.set(t("먼저 서비스에 연결하고 도구를 선택하세요.","Connect to a service and select a tool first."))
            return
        try:
            if simple.winfo_manager():
                value={k:field.get() for k,field in fields.items() if field.get()}
            else:
                value=json.loads(args.get("1.0","end"))
            required=state["items"][name].get("inputSchema",{}).get("required",[])
            if isinstance(value,dict) and any(value.get(k) is None for k in required):
                raise ValueError(t("필수 항목을 입력하세요.","Fill in the required fields."))
            if not isinstance(value,dict):
                raise ValueError("JSON object required")
        except ValueError as failure:
            status.set(str(failure))
            return
        if not Messages.askyesno("MCP",client.url+"\n"+name+"\n"+json.dumps(value,ensure_ascii=False,indent=2)+"\n\n"+t("위 내용을 서비스에 보내 도구를 실행할까요?","Send these values to the service and run the tool?"),parent=win):
            return
        state.pop("output",None)
        if not manage:insert_button.configure(state="disabled")
        def ready(output):
            if client!=state.get("client") or tools.get()!=name:
                return
            status.set(t("실행 완료","Tool complete"))
            result.delete("1.0","end")
            result.insert("1.0",output)
            state["output"]=True
            if not manage:insert_button.configure(state="normal")
        run(partial(client.call,name,value),ready)
    def insert():
        if not state.get("output") or s.busy:
            return
        value=result.get("1.0","end-1c")
        tool=tools.get()
        win.destroy()
        s.show_page("chat")
        s.prompt.insert("end"," [MCP · "+tool+"] "+value.replace("\n"," "))
    ttk.Button(bar,text=t("도구 실행","Run tool"),command=execute).pack(side="left")
    if manage:ttk.Button(bar,text=t("연결 해제","Disconnect"),command=disconnect).pack(side="left",padx=4)
    if manage:ttk.Button(bar,text=t("직접 추가 주소 삭제","Remove custom address"),command=forget).pack(side="left")
    use_chat=ttk.Button(bar,text=t("채팅에서 사용","Use in chat"),state="disabled")
    use_chat.pack(side="right",padx=5)
    if not manage:
        insert_button=ttk.Button(bar,text=t("결과를 채팅에 넣기","Insert result into chat"),command=insert,state="disabled")
        insert_button.pack(side="right")
    refresh()
    if embedded:__import__("studio_ui").bind_scroll(viewport)
    if address:
        chosen=next((k for k,v in endpoints_by_label.items() if v==address),"")
        if chosen:
            catalog.set(chosen)
            pick()
        else:
            endpoint.insert(0,address)
            status.set(t("연결을 눌러 도구를 가져오세요.","Connect to load tools."))
    if address and state.get("client"):
        def use_cached():
            profile["active_mcp"]=address
            s.savehistory()
            show_active(s)
            win.destroy()
            s.show_page("chat")
        use_chat.configure(state="normal",command=use_cached)
    if not manage:
        win.winfo_children()[0].pack_forget()
        top.pack_forget()
        credentials.pack_forget()
        title=BY_URL[address].name if address in BY_URL else parse.urlsplit(address).netloc
        win.title("MCP  ·  "+title)
        if not state.get("client"):
            provider=BY_URL.get(address)
            credentials.pack(fill="x",after=desc)
            if auto and provider and provider.auth in ("none","oauth","optional"):
                win.after_idle(connect)
            elif provider and provider.auth in ("none","optional"):
                connect()
            else:
                status.set(t("브라우저에서 로그인하면 이 채팅에서 도구를 사용할 수 있습니다.",
                             "Sign in with your browser to use tools in this chat."))
    elif auto:
        win.after_idle(connect)


def instructions(profile,names=()):
    skills=profile.get("skills",{})
    return "\n".join(f"[Skill {name}]\n{skills[name]['text'][:12000]}" for name in names if name in skills)


def ensure_skills(s):
    profile=s.profile
    data=profile.setdefault("skills",{})
    groups=profile.setdefault("skill_groups",{})
    if not profile.get("bundled_skills_removed"):
        legacy_folders={"examples","예시 스킬","Example skills"}
        for name,versions in EXAMPLES.items():
            if groups.get(name) in legacy_folders and data.get(name,{}).get("text") in versions:
                data.pop(name)
        # This title was installed automatically in previous versions.
        if data.get("MSS UI 검토",{}).get("text","").startswith("사용자가 지정한 제품과 화면을 확인하고 기존 코드와 실행 경로부터 살펴보세요."):
            data.pop("MSS UI 검토")
        for name in tuple(groups):
            if name not in data or groups[name] in legacy_folders:groups.pop(name)
        if "skill_folders" in profile:
            profile["skill_folders"][:]=[name for name in profile["skill_folders"] if name not in legacy_folders]
        for room in [profile,*profile.get("chat_archive",[])]:
            if "active_skills" in room:room["active_skills"]=[name for name in room["active_skills"] if name in data]
        profile["bundled_skills_removed"]=True
        s.savehistory()
    return data,groups


def skills(s,*,win=None):
    if win is None:return s.show_page("skills")
    profile=s.profile
    data,groups=ensure_skills(s)
    top=line(win)
    ttk.Label(top,text=t("채팅에서 @를 눌러 스킬을 적용하세요.","Type @ in chat to use a skill."),
              foreground=design.colors.muted,wraplength=310).pack(side="left",padx=5)
    ttk.Button(top,text=t("＋ 새 스킬","＋ New skill"),style="Accent.TButton",
               command=lambda:load()).pack(side="right",padx=4)
    ttk.Button(top,text=t("파일 가져오기","Import file"),command=lambda:read()).pack(side="right")
    table=ttk.Frame(win)
    table.pack(fill="both",expand=True,pady=8)
    table.columnconfigure(0,weight=1,uniform="skills")
    table.columnconfigure(1,weight=2,uniform="skills")
    table.rowconfigure(0,weight=1)
    card,left=polish.rounded_panel(table)
    card.grid(row=0,column=0,sticky="nsew",padx=(0,8))
    ttk.Label(left,text=t("내 스킬","My skills"),font=design.typeface(14,"bold")).pack(anchor="w",pady=4)
    chosen=""
    current=folders(s,left,groups,"skill_folders",lambda:chosen,lambda:refresh(),stacked=True)
    query=tk.StringVar()
    ttk.Entry(left,textvariable=query,width=8).pack(fill="x",pady=4)
    listing=tk.Listbox(left,exportselection=False,font=design.typeface(),bd=0,highlightthickness=0,
                       bg=design.colors.surface_hover,fg=design.colors.text)
    listing.pack(fill="both",expand=True)
    right=ttk.Frame(table,padding=(6,0))
    right.grid(row=0,column=1,sticky="nsew")
    ttk.Label(right,text=t("스킬 이름","Skill name")).pack(anchor="w",pady=(0,4))
    name=ttk.Entry(right)
    name.pack(fill="x",pady=(0,10))
    ttk.Label(right,text=t("이 스킬로 무엇을 할까요?","What should this skill do?")).pack(anchor="w")
    text=editor(right,6)
    info=tk.StringVar()
    actions=line(right)
    ttk.Label(actions,textvariable=info,wraplength=210).pack(side="left")
    ttk.Button(actions,text=t("저장","Save"),style="Accent.TButton",command=lambda:save()).pack(side="right")
    delete=ttk.Button(actions,text=t("삭제","Delete"),command=lambda:save(True))
    delete.pack(side="right",padx=5)
    visible=[]

    def load(key="",body="",draft_name=""):
        nonlocal chosen
        chosen=key
        name.delete(0,"end")
        name.insert(0,key or draft_name)
        item=data.get(key,{})
        text.delete("1.0","end")
        text.insert("1.0",item.get("text",body))
        text.edit_reset()
        delete.configure(state="normal" if key else "disabled")
        info.set(t("편집 중","Editing") if key else t("새 스킬 작성","New skill"))
        listing.selection_clear(0,"end")
        if key in visible:listing.selection_set(visible.index(key))
        if not key:name.focus_set()

    def refresh(key=None):
        wanted=chosen if key is None else key
        term=query.get().strip().casefold()
        visible[:]=[k for k in sorted(data,key=str.casefold) if term in k.casefold()
                    and (not current() or groups.get(k,"")==current())]
        listing.delete(0,"end")
        if visible:listing.insert("end",*visible)
        if wanted in visible:listing.selection_set(visible.index(wanted))

    def read():
        path=filedialog.askopenfilename(parent=win,filetypes=[("Markdown / TXT","*.md *.txt")])
        if not path:return
        try:
            file=Path(path)
            if file.stat().st_size>64_000:raise ValueError(t("64KB 이하인 스킬 파일을 선택하세요.","Choose a skill file up to 64 KB."))
            load("",file.read_text(encoding="utf-8-sig"),file.parent.name if file.name.lower()=="skill.md" else file.stem)
        except (OSError,ValueError) as failure:Messages.showerror(t("스킬","Skill"),str(failure),parent=win)

    def save(remove=False):
        key=name.get().strip()
        old=chosen
        body=text.get("1.0","end-1c").strip()
        if remove:
            if not old or not Messages.askyesno(old,t("이 스킬을 삭제할까요?","Delete this skill?"),parent=win,compact=True):return
        elif not key or len(key)>64 or any(c in key for c in '@"\n\r') or not body or len(body)>12000 or (old!=key and key in data):
            info.set(t("고유한 스킬 이름과 지침을 입력하세요.","Enter a unique name and instructions."))
            return
        data.pop(old,None)
        group=groups.pop(old,None) if old else current()
        if not remove:
            data[key]=dict(text=body)
            if group:groups[key]=group
        for room in [profile,*profile.get("chat_archive",[])]:
            if "active_skills" in room:
                room["active_skills"]=[key if n==old else n for n in room["active_skills"] if not (remove and n==old)]
        s.savehistory()
        refresh(key)
        load("" if remove else key)
        info.set(t("삭제됨","Deleted") if remove else t("저장됨","Saved"))

    listing.bind("<<ListboxSelect>>",lambda _:load(visible[listing.curselection()[0]]) if listing.curselection() else None)
    query.trace_add("write",lambda *_:refresh())
    refresh()
    load(visible[0] if visible else "")


def memory(s):
    win=Panel(s.root,t("장기 기억","Long-term memory"),"700x510")
    p=s.profile
    ttk.Label(win,text=t("현재 채팅에서만 기억하고 참고합니다.","Only this chat can use these memories.")).pack(anchor="w",pady=10)
    bar=line(win)
    use=tk.BooleanVar(value=p.get("use_memory",True))
    auto=tk.BooleanVar(value=p.get("auto_memory",True))
    Switch(bar,t("장기 기억 사용","Use memory"),use).pack(side="left")
    Switch(bar,t("자동 기억","Auto memory"),auto).pack(side="left",padx=16)
    foot=line(win)
    foot.pack_configure(side="bottom")
    box=editor(win,10)
    initial=p.get("memory","")
    box.insert("1.0",initial)
    count=tk.StringVar()
    def changed(*_):
        count.set(t(f'{len(box.get("1.0","end-1c")):,}자',f'{len(box.get("1.0","end-1c")):,} characters'))
        box.edit_modified(False)
    changed()
    box.bind("<<Modified>>",changed)
    def save():
        if initial!=p.get("memory","") and not Messages.askyesno("MSS AI Studio",t("기억이 바뀌었습니다. 편집 내용으로 덮어쓸까요?","Memories changed. Replace them with your edits?"),parent=win):return
        p.update(memory=box.get("1.0","end-1c").strip(),use_memory=use.get(),auto_memory=auto.get())
        s.savehistory()
        win.destroy()
    ttk.Label(foot,textvariable=count).pack(side="left")
    ttk.Button(foot,text=t("저장","Save"),command=save,style="Accent.TButton").pack(side="right")

def apply_skills(s):
    import studio_ui as ui
    data,_=ensure_skills(s)
    win=Panel(s.root,t("다음 메시지에 스킬 적용","Add a skill to your next message"),"680x540")
    ttk.Label(win,text=t("스킬을 클릭하거나 채팅에 @스킬이름을 입력하세요.","Choose a skill or type @skillname in chat.")).pack(anchor="w",pady=(3,10))
    viewport,body=ui.scroll_area(win)
    def select(name):
        current=s.draft_text.get()
        _,selected=skill_mentions.resolve(current,data)
        if name not in selected:s.draft_text.set(skill_mentions.marker(name)+" "+current)
        win.destroy()
        s.prompt.icursor("end")
        s.prompt.focus_set()
    for name,item in data.items():
        ttk.Button(body,text=name,style="Recent.TButton",command=lambda key=name:select(key)).pack(fill="x",pady=(6,2))
        ttk.Label(body,text=item["text"][:165],wraplength=540,foreground=ui.MUTED).pack(anchor="w",padx=12,pady=(0,5))
    ui.bind_scroll(viewport)


def show_active(s):
    address=s.profile.get("active_mcp","")
    btn=s.active_mcp
    btn.pack_forget()
    if address and mcp_runtime.enabled():
        label=s.profile.get("mcp_servers",{}).get(address,{}).get("name") or (BY_URL[address].name if address in BY_URL else parse.urlsplit(address).netloc)
        btn.configure(text="  "+label[:12],image=polish.logo(btn,label,18),compound="left")
        btn.pack(side="left",before=s.chat_picker)

def service_name(key,profile=None):
    config=(profile or {}).get("mcp_servers",{}).get(key)
    if config:return config["name"]
    if key in BY_URL:return BY_URL[key].name
    try:return parse.urlsplit(key).hostname or key
    except ValueError:return key


def mention_services(profile,*,connected_only=False,aliases=False):
    """Return the services users can select for a single message."""
    servers=profile.get("mcp_servers",{})
    linked=profile.get("mcp_connected",[])
    existing=dict.fromkeys(linked if connected_only else (*linked,*servers,*profile.get("mcp_urls",[]),*BY_URL))
    items={}
    for key in existing:
        name=service_name(key,profile)
        if name:
            items.setdefault("MCP: "+name,key)
            if aliases:
                for alias in (name,*MCP_ALIASES.get(name,())):items.setdefault(alias,key)
    return items


MCP_ALIASES={"Notion":("노션",),"Gmail":("지메일","구글메일"),"Google Drive":("구글 드라이브","구글드라이브"),
             "GitHub":("깃허브",),"Figma":("피그마",),"Linear":("리니어",)}


def use_selected(s,auto=False):
    catalog_view(s)

def google_credentials(parent,profile_id):
    existing=mcp_secrets.read(profile_id,mcp_auth.GOOGLE_CREDENTIAL)
    if existing.get("client_id") and existing.get("client_secret"):return existing
    action=__import__("inline").prompt("Google",t("Google 계정을 처음 연결하려면 개인용 Desktop app 자격 증명 JSON을 가져오세요.",
                                                "For the first Google connection, import your personal Desktop app credentials JSON."),
                                      parent=parent,compact=True,options=[
        (t("JSON 가져오기","Import JSON"),"import"),(t("Google 설정 열기","Open Google setup"),"setup"),(t("취소","Cancel"),None)])
    if action=="setup":
        webbrowser.open(mcp_auth.GOOGLE_GUIDE)
        return None
    if action!="import":return None
    name=filedialog.askopenfilename(parent=parent,filetypes=[("Google OAuth JSON","*.json")])
    if not name:return None
    data=Path(name)
    if data.stat().st_size>64_000:raise ValueError(t("Google 자격 증명 JSON을 선택하세요.","Select the Google credentials JSON."))
    record=json.loads(data.read_text(encoding="utf-8-sig")).get("installed",{})
    client_id,secret=record.get("client_id",""),record.get("client_secret","")
    if not isinstance(client_id,str) or not client_id.endswith(".apps.googleusercontent.com") or not isinstance(secret,str) or not secret:
        raise ValueError(t("Google Cloud에서 Desktop app 유형의 JSON을 내려받아 주세요.",
                           "Download the Desktop app credentials JSON from Google Cloud."))
    values={"client_id":client_id,"client_secret":secret}
    mcp_secrets.write(profile_id,mcp_auth.GOOGLE_CREDENTIAL,values)
    return values


def quick_connect(s,key,name,*,activate=False,reconnect=False):
    """Connect a remote service from the list and keep the current screen."""
    if getattr(s,"mcp_job",None) or s.exit_pending or not mcp_runtime.enabled():
        s.notify(t("현재 작업을 마친 후 다시 시도하세요.","Try again after the current job."))
        return False
    profile=s.profile
    spec=profile.get("mcp_servers",{}).get(key)
    url=spec["url"] if spec else key
    provider=BY_URL.get(url)
    try:
        if spec is None and provider is None:mcp_runtime.validate_url(url)
        Client(url)
    except ValueError as failure:
        Messages.showerror("MCP",str(failure),parent=s.root,compact=True)
        return False
    from disclosures import mcp_notice
    label=t(f"{name}에 연결할까요?",f"Connect to {name}?")
    if provider in DISCOVERY or (not provider and not spec):label+="\n"+parse.urlsplit(url).netloc
    label+="\n\n"+mcp_notice()
    if not Messages.askyesno("MCP",label,parent=s.root,compact=True):
        return False
    token=""
    google={}
    try:
        if url in mcp_auth.GOOGLE_SCOPES:
            google=google_credentials(s.root,profile["id"])
            if not google:return False
        needs_token=provider and provider.auth=="token" and not mcp_secrets.read(profile["id"],url).get("token")
    except (OSError,ValueError,TypeError,AttributeError) as failure:
        Messages.showerror("MCP",str(failure),parent=s.root,compact=True)
        return False
    if needs_token:
        token=askstring("MCP",t(f"{name} 개인 액세스 토큰을 입력하세요.",f"Enter a personal access token for {name}."),
                        parent=s.root,compact=True,secret=True)
        if not token or not token.strip():return False
        token=token.strip()
    pending=s.__dict__.setdefault("mcp_connecting",{})
    identity=profile["id"],key
    if activate and not profile.get("room_id"):
        from uuid import uuid4
        profile["room_id"]=uuid4().hex
    room=profile.get("room_id")
    pending[identity]=t("연결 중…","Connecting…")
    s.notify(pending[identity])
    def report():
        s.events.put(("mcp_connect_progress",(mcp_jobs.cancel_signal.get(),identity,t("브라우저에서 연결을 승인하세요.","Approve the connection in your browser."))))
    def job():
        signal=mcp_jobs.cancel_signal.get()
        client=RememberedClient(profile["id"],url,token) if token else remembered_client(profile["id"],url)
        if isinstance(client,RememberedClient):
            alive=lambda:not (s.exit_pending or signal.is_set())
            if reconnect and (url in mcp_auth.GOOGLE_SCOPES or url==NOTION_URL):
                report()
                tools=client.authorize("",google.get("client_id",""),google.get("client_secret",""),alive)
            else:tools=client.login(alive=alive,progress=report,**google)
        else:
            tools=client.connect()
        return client,tools
    def finish(ok,result):
        pending.pop(identity,None)
        if s.profile["id"]!=profile["id"] or not mcp_runtime.enabled():return
        current=s.profile
        if ok:
            client,tools=result
            connected(s,current,key,client,tools)
            if not spec and url not in BY_URL and url not in current.get("mcp_urls",[]):
                current.setdefault("mcp_urls",[]).append(url)
            if activate and room==current.get("room_id"):current["active_mcp"]=key
            s.savehistory()
            show_active(s)
            message=t(f"{name} 연결됨",f"{name} connected")
        else:
            message=t(f"{name} 연결 실패 · ",f"Could not connect to {name} · ")+str(result)[:200]
        if s.page=="mcp":s.show_page("mcp",refresh=True)
        s.notify(message)
    if not mcp_jobs.submit(s,job,finish):
        pending.pop(identity,None)
        return False
    return True


def catalog_view(s,manage=False,*,win=None,initial_query=None):
    import studio_ui as ui
    profile=s.profile
    sessions=getattr(s,"mcp_sessions",{})
    if win is None and manage:return s.show_page("mcp")
    if win is None:win=Panel(s.root,t("MCP · 이 채팅에서 사용","MCP · Use in this chat"),"825x600")
    if manage:
        from mcp_store import controls
        if not controls(s,win):return
    elif not mcp_runtime.enabled():
        ttk.Label(win,text=t("MCP 연결 메뉴에서 MCP 사용을 켜세요.","Enable MCP under MCP Connections.")).pack(anchor="w")
        return
    from disclosures import mcp_notice
    ttk.Label(win,text=mcp_notice(),foreground=ui.MUTED,wraplength=620,justify="left").pack(anchor="w",pady=(0,8))
    top=line(win)
    query=tk.StringVar(value=getattr(s,"mcp_query","") if manage and initial_query is None else initial_query or "")
    search=ttk.Entry(top,textvariable=query,width=14)
    ttk.Label(top,text=t("검색","Search")).pack(side="left",padx=(0,8))
    search.pack(side="left",fill="x",expand=True)
    def choose(url):
        win.destroy()
        if manage:
            mcp(s,url,embedded=True)
        elif not url:
            profile["active_mcp"]=""
            s.savehistory()
            show_active(s)
            s.show_page("chat")
        else:
            s.show_page("chat")
            mcp(s,url,manage=False,auto=True)
    if manage:
        def custom_connect():
            url=askstring("MCP",t("연결할 MCP 서버 주소를 입력하세요.","Enter the MCP server URL."),parent=s.root,compact=True)
            if not url or not url.strip():return
            url=url.strip()
            try:
                host=parse.urlsplit(url).hostname
            except ValueError:
                host=None
            if quick_connect(s,url,host or t("이 서버","this server")):s.show_page("mcp",refresh=True)
        ttk.Button(top,text=t("＋ 직접 연결","＋ Add by URL"),command=custom_connect).pack(side="right",padx=5)
    elif profile.get("active_mcp"):
        ttk.Button(top,text=t("이 채팅에서 해제","Remove from chat"),command=lambda:choose("")).pack(side="right",padx=5)
    custom=[u for u in profile.get("mcp_urls",[]) if u not in BY_URL]
    rank={name:i for i,name in enumerate(POPULAR)}
    catalog=sorted((*SERVICES,*DISCOVERY),key=lambda item:rank.get(item.name,len(rank)))
    entries=[(item.name,item.url,t(item.ko,item.en),item.auth,item.group) for item in catalog]
    entries.extend((u,u,"","custom","") for u in custom)
    entries.extend((spec["name"],key,spec.get("url",spec.get("package","")),"custom","")
                   for key,spec in profile.get("mcp_servers",{}).items())
    labels={"work":t("업무","Work"),"dev":t("개발","Development"),"reference":t("자료 검색","Reference")}
    counter={key:sum(profile.get("mcp_groups",{}).get(url,group)==key for _,url,_,_,group in entries)
             for key in labels}
    category_keys=["",*labels]
    category_choices=[t("전체","All")+f" ({len(entries)})",*(f"{labels[key]} ({counter[key]})" for key in labels)]
    active_category=getattr(s,"mcp_category","") if manage and initial_query is None else ""
    selection=ttk.Combobox(top,values=category_choices,state="readonly",width=15)
    selection.current(category_keys.index(active_category) if active_category in category_keys else 0)
    selection.pack(side="right",padx=(5,2))
    toolbar=line(win)
    summary=tk.StringVar()
    ttk.Label(toolbar,textvariable=summary,foreground=ui.MUTED).pack(side="left",padx=4)
    view,body=ui.scroll_area(win)
    status_labels=s.__dict__.setdefault("mcp_state_labels",{}) if manage else {}
    if manage:status_labels.clear()
    def select_service(url,name,connected_before,local):
        if connected_before and not manage:
            profile["active_mcp"]=url
            s.savehistory()
            win.destroy()
            s.show_page("chat")
            show_active(s)
        elif local:
            choose(url)
        else:
            started=quick_connect(s,url,name,activate=not manage)
            if started and manage:s.show_page("mcp",refresh=True)
            elif started:
                win.destroy()
                s.show_page("chat")
    def render_row(name,url,detail,group):
        category=labels.get(group,group)
        row=ttk.Frame(body,padding=(6,8))
        row.pack(fill="x",pady=2)
        polish.badge(row,name)
        selected=not manage and profile.get("active_mcp")==url
        is_connected=(profile["id"],url) in sessions
        remembered=url in profile.get("mcp_connected",[])
        identity=profile["id"],url
        progress=getattr(s,"mcp_connecting",{}).get(identity,"")
        connected_before=is_connected or remembered
        spec=profile.get("mcp_servers",{}).get(url)
        local=bool(spec and (spec["transport"]!="streamable-http" or spec.get("credential")))
        if manage and connected_before:
            label=t("옵션","Options")
            action=lambda u=url:choose(u)
        else:
            label=t("적용","Use") if connected_before and not manage else t("연결","Connect")
            action=lambda u=url,n=name,c=connected_before,l=local:select_service(u,n,c,l)
        ttk.Button(row,text=label,width=10,style="Quiet.TButton" if connected_before else "TButton",
                   state="disabled" if progress else "normal",command=action).pack(side="right",padx=6)
        state=t("연결됨","Connected") if connected_before else ""
        variable=tk.StringVar(value=progress or state)
        status_labels[identity]=variable
        ttk.Label(row,textvariable=variable,foreground=ui.MUTED).pack(side="right",padx=8)
        title=("✓  " if selected else "")+name[:52]+("  ·  "+category if category else "")
        ttk.Label(row,text=title,font=(ui.FACE,10,"bold")).pack(anchor="w")
        if detail:ttk.Label(row,text=detail,foreground=ui.MUTED).pack(anchor="w")
        ui.bind_scroll(view,row)
    shown=[]
    def show_results():
        for args in shown:render_row(*args)
        summary.set(t(f"{len(shown)}개",f"{len(shown)} services") if shown else t("검색 결과가 없어요.","No results."))
    def filter_rows(*_):
        for row in body.winfo_children():row.destroy()
        status_labels.clear()
        group_filter=category_keys[selection.current()]
        if manage:s.mcp_query,s.mcp_category=query.get(),group_filter
        terms=query.get().casefold().split()
        shown.clear()
        for name,url,detail,_,group in entries:
            group=profile.get("mcp_groups",{}).get(url,group)
            if group_filter and group!=group_filter:continue
            text=" ".join((name,url,detail,labels.get(group,group))).casefold()
            if all(term in text for term in terms):shown.append((name,url,detail,group))
        show_results()
        view.yview_moveto(0)
    query.trace_add("write",filter_rows)
    selection.bind("<<ComboboxSelected>>",filter_rows)
    ui.bind_scroll(view)
    filter_rows()
    search.focus_set()


def saved_connection(s,key,*,manage,embedded):
    from mcp_store import task,inspect_notice
    profile=s.profile
    spec=profile.get("mcp_servers",{}).get(key)
    if not spec:return
    if embedded:
        win=ttk.Frame(s.pages["mcp"])
        win.pack(fill="both",expand=True)
        ttk.Button(win,text=t("‹ 연결 목록","‹ All connections"),
                   command=lambda:s.show_page("mcp",refresh=True)).pack(anchor="w")
    else:win=Panel(s.root,spec["name"],"760x540")
    ttk.Label(win,text=inspect_notice(spec),wraplength=570,font=design.typeface(16,"bold")).pack(anchor="w",pady=7)
    status=tk.StringVar(value=t("연결하면 도구 목록을 가져옵니다.","Connect to load tools."))
    ttk.Label(win,textvariable=status,wraplength=570).pack(anchor="w",pady=4)
    toolbar=line(win)
    names=ttk.Combobox(win,state="readonly")
    names.pack(fill="x",pady=5)
    schema=tk.StringVar()
    ttk.Label(win,textvariable=schema,wraplength=565,foreground=design.colors.muted).pack(anchor="w")
    args=editor(win,3,False)
    args.insert("1.0","{}")
    output=editor(win,5)
    cached=s.__dict__.setdefault("mcp_sessions",{})
    cache_id=profile["id"],key
    client=mcp_runtime.Client(profile["id"],key,spec)
    tools={}
    def hint(event=None):
        tool=tools.get(names.get(),{})
        properties=tool.get("inputSchema",{}).get("properties",{})
        detail=tool.get("description","") or ""
        schema.set(detail[:150]+"  "+json.dumps({k:v.get("type","") for k,v in properties.items()},ensure_ascii=False)[:300])
    def apply(result):
        tools.clear()
        tools.update(result)
        names.configure(values=sorted(tools))
        names.set(next(iter(sorted(tools)),""))
        hint()
        status.set(t(f"연결 완료 · 도구 {len(tools)}개",f"Connected · {len(tools)} tools"))
        use_in_chat.configure(state="normal")
    names.bind("<<ComboboxSelected>>",hint)
    def connect():
        if not mcp_runtime.enabled():return
        if spec["transport"] in ("npm","pypi") and cache_id not in cached:
            notice=t("이 서버 패키지를 설치하고 내 컴퓨터에서 실행할까요?",
                     "Install and run this server package on this PC?")
            if spec["transport"]=="npm" and not mcp_runtime.npm_available():
                notice+="\n"+t("Node.js LTS와 npm도 설치합니다.","This also installs Node.js LTS and npm.")
            if not Messages.askyesno("MCP",notice+"\n\n"+inspect_notice(spec),parent=win):
                return
        status.set(t("연결하고 있습니다…","Connecting…"))
        def finish(result):
            connected(s,profile,key,client,result)
            s.savehistory()
            apply(result)
        task(s,win,client.connect,finish,status)
    ttk.Button(toolbar,text=t("연결","Connect"),style="Accent.TButton",command=connect).pack(side="left")
    def execute():
        if not mcp_runtime.enabled() or cache_id not in cached or names.get() not in tools:return
        name=names.get()
        try:
            value=json.loads(args.get("1.0","end"))
            if not isinstance(value,dict):raise ValueError("JSON object required.")
        except ValueError as failure:
            status.set(str(failure))
            return
        if not Messages.askyesno("MCP",inspect_notice(spec)+"\n"+name+"\n"+json.dumps(value,ensure_ascii=False,indent=2),parent=win):return
        def done(value):
            output.delete("1.0","end")
            output.insert("1.0",value)
            status.set(t("실행 완료","Tool complete"))
        task(s,win,lambda:client.call(name,value),done,status)
    ttk.Button(toolbar,text=t("도구 실행","Run tool"),command=execute).pack(side="left",padx=6)
    if manage and spec["transport"]=="streamable-http":
        def oauth():
            win.destroy()
            mcp(s,spec["url"],embedded=embedded)
        ttk.Button(toolbar,text=t("브라우저 로그인","Browser sign-in"),command=oauth).pack(side="left")
    if manage:
        def remove():
            if not Messages.askyesno("MCP",t("이 연결 설정과 저장된 자격 증명을 삭제할까요?","Delete this connection and its stored credentials?"),parent=win):return
            try:mcp_secrets.write(profile["id"],key,{})
            except OSError as failure:
                status.set(str(failure))
                return
            profile["mcp_servers"].pop(key,None)
            profile["mcp_connected"]=[item for item in profile.get("mcp_connected",[]) if item!=key]
            cached.pop(cache_id,None)
            for room in [profile,*profile.get("chat_archive",[])]:
                if room.get("active_mcp")==key:room["active_mcp"]=""
            s.savehistory()
            show_active(s)
            win.destroy()
            s.show_page("mcp",refresh=True)
        ttk.Button(toolbar,text=t("설정 삭제","Remove setup"),command=remove).pack(side="right")
    else:
        def add_to_chat():
            value=output.get("1.0","end-1c")
            if value and mcp_runtime.enabled():
                name=names.get()
                win.destroy()
                s.prompt.insert("end"," [MCP · "+name+"] "+value)
        ttk.Button(toolbar,text=t("결과를 채팅에 넣기","Insert result into chat"),command=add_to_chat).pack(side="right")
    def activate():
        profile["active_mcp"]=key
        s.savehistory()
        show_active(s)
        win.destroy()
        s.show_page("chat")
    use_in_chat=ttk.Button(toolbar,text=t("채팅에서 사용","Use in chat"),command=activate,state="disabled")
    use_in_chat.pack(side="right",padx=(4,0))
    if cache_id in cached:apply(cached[cache_id][1])
