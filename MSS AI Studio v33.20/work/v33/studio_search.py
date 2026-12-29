
"""Search the settings, model catalog and MCP connections from one place."""
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import ttk

from inline import Panel
from knowledge import t


def matches(profile, query):
    import catalog
    import connections
    import studio26

    words=query.casefold().split()
    rows=[]
    def add(kind,key,title,*terms):
        searchable=" ".join([title,kind,*terms]).casefold()
        if all(word in searchable for word in words):
            rows.append((kind,key,title))
    for key,ko,en,terms in studio26.SETTING_SECTIONS:
        add("settings",key,t(ko,en),"설정 settings",ko,en,terms)
    for key,title in catalog.TITLES.items():
        add("models",key,title,"모델 model",key,catalog.brand(key))
    for service in (*connections.SERVICES,*connections.DISCOVERY):
        add("mcp",service.url,service.name,service.ko,service.en,service.url)
    for url in profile.get("mcp_urls",[]):
        if url not in connections.BY_URL:
            add("mcp",url,urlsplit(url).netloc or url,url)
    for key,spec in profile.get("mcp_servers",{}).items():
        add("mcp",key,spec["name"],spec.get("url",spec.get("package","")))
    return rows


def open_search(s):
    if s.root.grab_current():return
    import connections
    import polish
    import studio26

    win=Panel(s.root,t("통합 검색","Search Studio"),"690x520")
    query=tk.StringVar()
    entry=ttk.Entry(win,textvariable=query)
    entry.pack(fill="x",pady=(2,8))
    categories={"settings":t("설정","Settings"),"models":t("모델","Model"),"mcp":"MCP"}
    results=ttk.Treeview(win,columns=("kind",),show="tree headings",selectmode="browse",height=10)
    results.heading("#0",text=t("검색 결과","Results"))
    results.heading("kind",text=t("종류","Type"))
    results.column("#0",width=340,minwidth=150)
    results.column("kind",width=120,minwidth=75,stretch=False)
    results.pack(fill="both",expand=True)
    footer=ttk.Frame(win)
    footer.pack(fill="x",pady=8)
    status=tk.StringVar()
    ttk.Label(footer,textvariable=status).pack(side="left")
    rows=[]
    def update(*_):
        rows[:]=matches(s.profile,query.get())
        results.delete(*results.get_children())
        for i,(kind,key,title) in enumerate(rows):
            icon={"settings":"settings","models":"box","mcp":"mcp"}[kind]
            results.insert("","end",iid=str(i),text=title,image=polish.icon(win,icon),values=(categories[kind],))
        if rows:results.selection_set("0")
        status.set(t(f"{len(rows)}개 결과",f"{len(rows)} results") if rows else t("검색 결과가 없어요.","No results."))
        go.configure(state="normal" if rows else "disabled")
    def choose(event=None):
        selected=results.selection()
        if not selected:return "break"
        kind,key,title=rows[int(selected[0])]
        win.destroy()
        if kind=="settings":studio26.settings(s,focus=key)
        elif kind=="models":s.select_catalog(key)
        else:
            spec=s.profile.get("mcp_servers",{}).get(key)
            term=title if spec or key in connections.BY_URL else key
            s.show_page("mcp",refresh=True,query=term)
        return "break"
    def move(step):
        if rows:
            selected=results.selection()
            i=max(0,min(len(rows)-1,(int(selected[0]) if selected else 0)+step))
            results.selection_set(str(i))
            results.see(str(i))
        return "break"
    go=ttk.Button(footer,text=t("열기","Open"),style="Accent.TButton",command=choose)
    go.pack(side="right")
    for widget in (entry,results,go):
        widget.bind("<Return>",choose)
        widget.bind("<Escape>",lambda _:(win.destroy(),"break")[1])
    entry.bind("<Down>",lambda _:move(1))
    entry.bind("<Up>",lambda _:move(-1))
    results.bind("<Double-1>",choose)
    query.trace_add("write",update)
    update()
    entry.focus_set()

