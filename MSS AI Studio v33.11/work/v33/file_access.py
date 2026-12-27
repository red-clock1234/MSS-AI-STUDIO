"""Permissions for user-selected chat files. No shell or background access."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from inline import Panel,Messages
from knowledge import t

MODES=("off","ask","auto","allow")

def mode():
    import studio26
    value=studio26.prefs().get("chat_file_access","auto")
    return value if value in MODES else "ask"

def choices():
    return [
        (t("끔","Off"),t("채팅에서 파일 열기, 편집, 저장을 차단합니다.","Block opening, editing and saving chat files.")),
        (t("매번 묻기","Ask every time"),t("파일을 열거나 편집을 시작하거나 저장할 때마다 확인합니다.","Confirm each open, edit session and save.")),
        (t("자동 검토","Auto review"),t("덮어쓰기, 코드 저장, 민감한 파일, 채팅에 내용 추가 시 확인합니다.","Confirm overwrites, code saves, sensitive names and adding content to chat.")),
        (t("모두 허용","Allow all"),t("직접 선택한 파일은 추가 확인 없이 엽니다. 저장할 위치는 직접 고릅니다.","Work with selected files without extra prompts. You still pick where to save."))]

def label():
    return choices()[MODES.index(mode())][0]

def choose(parent,changed):
    import studio_ui as ui,studio26
    win=Panel(parent,t("파일 작업 권한","File permissions"),"635x465")
    viewport,body=ui.scroll_area(win)
    ttk.Label(body,text=t("이 기기의 채팅 파일과 문서 첨부에 적용됩니다.","Applies to chat files and document attachments on this device."),foreground=ui.MUTED).pack(anchor="w",pady=(8,16))
    def select(value):
        studio26.save_prefs(dict(studio26.prefs(),chat_file_access=value))
        win.destroy()
        changed()
    for key,(title,hint),icon in zip(MODES,choices(),("⊘","?","◇","✓")):
        active=key==mode()
        frame=tk.Frame(body,bg=ui.ACTIVE if active else ui.WHITE,padx=12,pady=8,cursor="hand2",takefocus=True)
        frame.pack(fill="x",pady=2)
        for text,col,row,color,size in [(icon,0,0,ui.MINT,13),(title,1,0,ui.INK,11),(hint,1,1,ui.MUTED,10),("✓" if active else "",2,0,ui.INK,12)]:
            tk.Label(frame,text=text,background=frame["bg"],fg=color,font=(ui.FACE,size),wraplength=455,justify="left",anchor="w").grid(column=col,row=row,padx=6,sticky="w")
        frame.columnconfigure(1,weight=1)
        for w in [frame,*frame.winfo_children()]:
            w.bind("<Button-1>",lambda e,k=key:select(k))
        frame.bind("<Return>",lambda e,k=key:select(k))
    ui.bind_scroll(viewport)

def permit(parent,operation,paths=()):
    value=mode()
    title=t("파일 작업 권한","File permissions")
    if value=="off":
        Messages.showinfo(title,t("파일 작업이 꺼져 있습니다. 설정 → 파일 작업 권한에서 변경하세요.","File access is off. Change it in Settings → File permissions."),parent=parent)
        return False
    paths=[Path(p) for p in paths]
    if value=="auto":
        sensitive=any(p.name.startswith(".") or any(k in p.name.casefold() for k in ("password","secret","credential","token","비밀번호","암호","개인정보")) for p in paths)
        risky=operation=="save" and any(p.exists() or p.suffix.lower() not in (".txt",".md",".json",".jsonl",".csv",".yaml",".xml") for p in paths)
        if not sensitive and not risky and operation!="share":return True
    if value=="allow":return True
    question={"open":t("선택한 파일을 열까요?","Open selected files?"),
              "edit":t("선택한 파일의 복사본을 편집할까요?","Edit a copy of this file?"),
              "save":t("아래 위치에 저장할까요?","Save to this destination?"),
              "share":t("파일 내용을 채팅에 넣을까요? 보낸 내용은 대화 기록에 남습니다.","Include file contents in chat? Sent content is kept in the conversation.")}[operation]
    if operation=="save" and any(p.exists() for p in paths):
        question+="\n"+t("기존 파일의 내용이 바뀝니다.","Existing contents will be replaced.")
    return bool(Messages.askyesno(title,question+"\n\n"+"\n".join(map(str,paths)),parent=parent))

