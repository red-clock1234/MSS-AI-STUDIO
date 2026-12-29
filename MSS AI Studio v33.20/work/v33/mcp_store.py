"""In-app MCP Registry, import and connection panels."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog
import design
from inline import Panel,Messages,Switch,prompt
from knowledge import t
import mcp_runtime as runtime
import mcp_secrets
import mcp_jobs

def task(s,win,work,done,notice):
    def complete(ok,value):
        if not win.winfo_exists():return
        if ok:done(value)
        else:notice.set(str(value)[:450])
    return mcp_jobs.submit(s,work,complete,win)

def controls(s,win):
    import connections,studio26,polish
    bar=ttk.Frame(win)
    bar.pack(fill="x",pady=(0,10))
    on=tk.BooleanVar(value=runtime.enabled())
    def changed():
        studio26.save_prefs(dict(studio26.prefs(),mcp_enabled=on.get()))
        if not on.get():s.stop_mcp(refresh=False,notify=False)
        connections.show_active(s)
        s.show_page("mcp",refresh=True)
    Switch(bar,t("MCP 사용","Enable MCP"),on,changed).pack(side="left")
    ttk.Button(bar,text=t("스토어","Store"),image=polish.icon(win,"box"),compound="left",
               command=lambda:store_page(s),state="normal" if on.get() else "disabled").pack(side="right")
    if getattr(s,"mcp_job",None):
        ttk.Button(bar,text=t("MCP 중지","Stop MCP"),command=s.stop_mcp).pack(side="left",padx=8)
    actions=ttk.Frame(win)
    def advanced():
        if actions.winfo_manager():actions.pack_forget()
        else:actions.pack(fill="x",after=bar,pady=(0,9))
    ttk.Button(bar,text=t("고급 ▾","Advanced ▾"),style="Quiet.TButton",
               command=advanced,state="normal" if on.get() else "disabled").pack(side="right",padx=5)
    if studio26.prefs().get("expert") and on.get():advanced()
    for title,command in (
        (t("폴더 및 연결 옵션","Folders and connection options"),lambda:legacy_options(s)),
        (t("설정 파일","Config file"),lambda:open_config(s)),
        (t("JSON 붙여넣기","Paste JSON"),lambda:paste_config(s)),
        (t("Inspector","Inspector"),lambda:inspection(s)),
    ):
        ttk.Button(actions,text=title,command=command,state="normal" if on.get() else "disabled").pack(side="left",padx=(6,0))
    notice=tk.StringVar()
    def node():
        if not Messages.askyesno("Node.js / npm",t("Windows 앱 설치 관리자로 Node.js LTS를 설치할까요?","Install Node.js LTS using Windows App Installer?"),parent=win):return
        task(s,win,runtime.setup_node,lambda _:notice.set(t("Node.js/npm 설치 완료","Node.js/npm is ready")),notice)
    ttk.Button(actions,text=t("npm 준비","Set up npm"),command=node,state="normal" if on.get() else "disabled").pack(side="left",padx=6)
    ttk.Label(win,textvariable=notice,foreground=design.colors.muted,wraplength=600).pack(anchor="w")
    return on.get()

def legacy_options(s):
    import connections
    for child in s.pages["mcp"].winfo_children():child.destroy()
    connections.mcp(s,embedded=True)


def inspect_notice(spec):
    target=spec.get("url") or runtime.package_parts(spec["transport"],spec["package"],spec.get("version",""))
    return spec["name"]+"  ·  "+spec["transport"]+"\n"+target

def import_entries(s,win,raw,status):
    try:entries=list(runtime.import_json(raw))
    except (ValueError,TypeError) as error:
        status.set(str(error))
        return
    listing="\n\n".join(inspect_notice(spec) for spec,_ in entries)
    if not Messages.askyesno(t("MCP 설정 가져오기","Import MCP configuration"),
                             t("아래 연결 설정을 저장할까요?","Save these server configurations?")+"\n\n"+listing,parent=win):
        return
    keys=[]
    try:
        for spec,secrets in entries:
            keys.append(runtime.store(s.profile,spec,secrets))
        s.savehistory()
    except (ValueError,OSError) as error:
        for key in keys:
            s.profile["mcp_servers"].pop(key,None)
            try:mcp_secrets.write(s.profile["id"],key,{})
            except OSError:pass
        status.set(str(error))
        return
    win.destroy()
    s.show_page("mcp",refresh=True)
    s.notify(t(f"MCP 설정 {len(keys)}개를 가져왔습니다.",f"Imported {len(keys)} MCP configurations."))

def open_config(s):
    if not runtime.enabled():return
    path=filedialog.askopenfilename(parent=s.root,filetypes=[("JSON","*.json")])
    if not path:return
    try:
        file=Path(path)
        if file.stat().st_size>512000:raise ValueError(t("512KB 이하의 JSON을 선택하세요.","Choose a JSON file up to 512 KB."))
        raw=file.read_text(encoding="utf-8-sig")
    except (OSError,ValueError) as error:
        Messages.showerror("MCP",str(error),parent=s.root)
        return
    paste_config(s,raw)

def paste_config(s,raw=""):
    if not runtime.enabled():return
    win=Panel(s.root,t("MCP 설정 가져오기","Import MCP configuration"),"720x510")
    row=ttk.Frame(win)
    row.pack(side="bottom",fill="x",pady=8)
    status=tk.StringVar()
    ttk.Label(win,textvariable=status,wraplength=620).pack(side="bottom",anchor="w")
    ttk.Label(win,text=t("mcpServers JSON · HTTPS/SSE, npx 또는 uvx","mcpServers JSON · HTTPS/SSE, npx or uvx")).pack(anchor="w",pady=6)
    box=tk.Text(win,wrap="word",height=8,undo=True,font=(design.code,10),padx=10,pady=8)
    box.pack(fill="both",expand=True)
    box.insert("1.0",raw)
    ttk.Button(row,text=t("확인 후 가져오기","Review and import"),style="Accent.TButton",
               command=lambda:import_entries(s,win,box.get("1.0","end-1c"),status)).pack(side="right")
    box.focus_set()

def store_page(s):
    import studio_ui as ui
    if not runtime.enabled():return
    win=Panel(s.root,t("MCP 스토어","MCP Store"),"910x660")
    bar=ttk.Frame(win)
    bar.pack(fill="x",pady=6)
    search=ttk.Entry(bar)
    search.pack(side="left",fill="x",expand=True,padx=(0,8))
    status=tk.StringVar(value=t("서버 이름을 검색하세요.","Search by server name."))
    ttk.Label(win,textvariable=status,wraplength=600).pack(anchor="w",pady=(3,8))
    viewport,body=ui.scroll_area(win)
    cursor=""
    current=""
    def fetch(next_page=False):
        nonlocal current,cursor
        if getattr(s,"mcp_job",None):return
        if not next_page:
            current=search.get().strip()
            cursor=""
        status.set(t("Registry 검색 중…","Searching the Registry…"))
        def show(result):
            nonlocal cursor
            items,cursor=result
            for child in body.winfo_children():child.destroy()
            status.set(t(f"검색 결과 {len(items)}개",f"{len(items)} results"))
            for item in items:
                choices=runtime.options(item)
                row=ttk.Frame(body,padding=10)
                row.pack(fill="x")
                direct=next((spec for _,spec,fields in choices
                             if spec["transport"]=="streamable-http" and not any(f["required"] for f in fields)),None)
                def select(entry=item,options=choices,spec=direct):
                    import connections
                    if spec:
                        if connections.quick_connect(s,spec["url"],spec["name"]):win.destroy()
                    else:configure(s,entry,options)
                ttk.Button(row,text=t("연결","Connect") if direct else t("설치 및 연결","Install and connect"),
                           state="normal" if choices else "disabled",command=select).pack(side="right")
                ttk.Label(row,text=item.get("title") or item.get("name","MCP"),font=design.typeface(16,"bold"),wraplength=405).pack(anchor="w")
                ttk.Label(row,text=str(item.get("description",""))[:135],wraplength=405,foreground=design.colors.muted).pack(anchor="w")
            more.configure(state="normal" if cursor else "disabled")
            viewport.yview_moveto(0)
            ui.bind_scroll(viewport)
        task(s,win,lambda:runtime.search_registry(current,cursor),show,status)
    more=ttk.Button(bar,text=t("다음","Next"),command=lambda:fetch(True),state="disabled")
    more.pack(side="right")
    ttk.Button(bar,text=t("검색","Search"),style="Accent.TButton",command=fetch).pack(side="right",padx=6)
    search.bind("<Return>",lambda _:fetch())
    search.focus_set()

def configure(s,entry,choices):
    import connections
    import studio_ui as ui
    win=Panel(s.root,t("서버 설치 및 연결","Install and connect"),"730x540")
    picker=ttk.Combobox(win,state="readonly",values=[item[0] for item in choices])
    picker.pack(fill="x",pady=5)
    picker.current(0)
    footer=ttk.Frame(win)
    footer.pack(side="bottom",fill="x",pady=8)
    status=tk.StringVar()
    ttk.Label(win,textvariable=status,wraplength=550).pack(anchor="w")
    view,body=ui.scroll_area(win)
    inputs=[]
    def change(event=None):
        for child in body.winfo_children():child.destroy()
        inputs.clear()
        _,spec,fields=choices[picker.current()]
        ttk.Label(body,text=inspect_notice(spec),wraplength=600,font=design.typeface(15,"bold")).pack(anchor="w",pady=6)
        if spec["transport"] in ("npm","pypi"):
            ttk.Label(body,text=t("선택한 패키지가 내 컴퓨터에서 실행됩니다. 게시자와 이름을 확인하세요.",
                                  "The package runs on this PC. Review the publisher and package name."),wraplength=580).pack(anchor="w",pady=6)
        if spec["transport"]=="npm" and not runtime.npm_available():
            ttk.Label(body,text=t("필요한 Node.js LTS와 npm을 먼저 설치합니다.","Node.js LTS and npm will be installed first."),
                      wraplength=565,foreground=design.colors.muted).pack(anchor="w",pady=5)
        for field in fields:
            ttk.Label(body,text=(field["name"] or field["kind"])+(" *" if field["required"] else ""),wraplength=580).pack(anchor="w")
            if field["description"]:ttk.Label(body,text=field["description"],wraplength=550,foreground=design.colors.muted).pack(anchor="w")
            box=ttk.Entry(body,show="•" if field["secret"] else "")
            box.insert(0,field["default"] if "{" not in field["default"] else "")
            box.pack(fill="x",pady=(1,6))
            inputs.append((field,box))
        ui.bind_scroll(view)
    def install():
        if not runtime.enabled() or getattr(s,"mcp_job",None):return
        _,spec,_=choices[picker.current()]
        credentials={}
        for field,box in inputs:
            value=box.get().strip()
            if not value and field["required"]:
                status.set(t("필수 항목을 입력하세요.","Fill in required fields."))
                box.focus_set()
                return
            if not value:continue
            kind,name=field["kind"],field["name"]
            if kind=="arg":
                if name.startswith("-"):credentials.setdefault("args",[]).append(name)
                credentials.setdefault("args",[]).append(value)
            else:credentials.setdefault("env" if kind=="env" else "headers",{})[name]=value
        try:
            key=runtime.store(s.profile,dict(spec),credentials)
            s.savehistory()
        except (ValueError,OSError) as error:
            status.set(str(error))
            return
        def connect():
            client=runtime.Client(s.profile["id"],key,s.profile["mcp_servers"][key])
            return client,client.connect()
        def ready(value):
            client,tools=value
            connections.connected(s,s.profile,key,client,tools)
            s.savehistory()
            win.destroy()
            s.show_page("mcp",refresh=True)
            s.notify(t(f"연결 완료 · 도구 {len(tools)}개",f"Connected · {len(tools)} tools"))
        status.set(t("연결 중… 처음에는 패키지를 받는 데 시간이 걸릴 수 있습니다.","Connecting… first-time package setup may take a moment."))
        def attempt():
            try:return connect(),None
            except Exception as error:return None,str(error)
        def finish(result):
            value,error=result
            if error:
                win.destroy()
                s.show_page("mcp",refresh=True)
                s.notify(t("설정을 저장했습니다. 목록에서 다시 연결하세요. ","Saved. Retry from Connect. ")+error[:130])
            else:ready(value)
        task(s,win,attempt,finish,status)
    picker.bind("<<ComboboxSelected>>",change)
    ttk.Button(footer,text=t("설치 및 연결","Install and connect"),style="Accent.TButton",command=install).pack(side="right")
    change()

def inspection(s):
    if not runtime.enabled():return
    win=Panel(s.root,"MCP Inspector","720x480")
    ttk.Label(win,text=t("공개 서버 주소로 연결과 도구 목록을 검사합니다.","Check connectivity and tools for a public server URL.")).pack(anchor="w",pady=8)
    field=ttk.Entry(win)
    field.pack(fill="x",pady=4)
    status=tk.StringVar()
    ttk.Label(win,textvariable=status,wraplength=570).pack(anchor="w")
    result=tk.Text(win,height=6,wrap="word",font=(design.code,10),padx=10,pady=8)
    result.pack(fill="both",expand=True)
    def finish(value):
        status.set(t("검사 완료","Check complete"))
        result.delete("1.0","end")
        result.insert("1.0",value)
    def run():
        url=field.get().strip()
        if not runtime.npm_available() and not Messages.askyesno("Node.js / npm",
            t("Inspector를 실행하기 전에 Node.js LTS와 npm을 설치할까요?","Install Node.js LTS and npm to run Inspector?"),parent=win):return
        status.set(t("Inspector로 검사 중…","Checking with Inspector…"))
        task(s,win,lambda:runtime.inspector(url),finish,status)
    ttk.Button(win,text=t("도구 목록 검사","Test tool list"),command=run,style="Accent.TButton").pack(anchor="e",pady=8)

