"""A single in-app screen for the user, their data and reply preferences."""
import tkinter as tk
from tkinter import ttk
from knowledge import CHAR_LIMITS,SAMPLING,reply_limit,t
from language import caption
from inline import Panel,Switch,Messages

def build(s,root):
    import studio_ui as ui
    s.profile_window=win=s.pages["profile"]
    outer=ttk.Frame(win)
    outer.pack(fill="both",expand=True)
    import design
    viewport,form=ui.scroll_area(outer,maximum=design.PROFILE_WIDTH)
    header=ttk.Frame(form,padding=(14,8))
    header.pack(fill="x")
    header.columnconfigure(1,weight=1)
    ttk.Label(header,text=caption("프로필 선택","Select profile")).grid(row=0,column=0,sticky="w",padx=(0,10))
    s.profilebox=ttk.Combobox(header,state="readonly")
    s.profilebox.grid(row=0,column=1,sticky="ew")
    ttk.Button(header,text=caption("새 프로필","New profile"),command=s.newprofile,style="Quiet.TButton").grid(row=0,column=2,padx=(8,0))
    ttk.Label(header,text=caption("이름","Name")).grid(row=1,column=0,sticky="w",pady=(8,0))
    name=tk.StringVar()
    name_field=ttk.Entry(header,textvariable=name)
    name_field.grid(row=1,column=1,sticky="ew",pady=(8,0))

    response=ttk.LabelFrame(form,text=caption("답변 설정","Reply settings"),padding=(16,12))
    response.pack(fill="x",padx=14,pady=(6,2))
    response.columnconfigure(1,weight=1)
    for line in range(4):response.rowconfigure(line,pad=9)
    tone=tk.StringVar()
    tone_editor=ttk.Entry(response,textvariable=tone)
    ttk.Label(response,text=caption("기본 말투","Default tone")).grid(row=0,column=0,sticky="w",pady=4,padx=(0,10))
    tone_editor.grid(row=0,column=1,columnspan=3,sticky="ew")
    ttk.Label(response,text=caption("답변 길이","Reply length")).grid(row=1,column=0,sticky="w",pady=4)
    lengths=[caption("자동","Auto")]+[t(f"{value:,}자",f"{value:,} chars") for value in CHAR_LIMITS[1:]]
    length=ttk.Combobox(response,state="readonly",values=lengths,width=16)
    length.grid(row=1,column=1,sticky="w")
    ttk.Label(response,text=caption("생성 방식","Generation")).grid(row=1,column=2,sticky="e",padx=(9,5))
    styles=[caption("기본","Default"),caption("정확하게","Precise"),caption("균형 있게","Balanced"),caption("창의적으로","Creative")]
    sampling=ttk.Combobox(response,state="readonly",values=styles,width=13)
    sampling.grid(row=1,column=3,sticky="ew")

    ttk.Label(response,text=caption("문체","Writing style")).grid(row=2,column=0,sticky="w",pady=5)
    writing=ttk.Combobox(response,values=[caption("기본","Default"),caption("대화체","Conversational"),caption("문어체","Formal prose"),caption("보고서체","Report style"),caption("개조식 · 항목별로","Bullet points"),caption("서술형 · 문단으로","Narrative paragraphs")])
    writing.grid(row=2,column=1,columnspan=3,sticky="ew")
    ttk.Label(response,text=caption("본문은 설정한 글자 수에 맞춰 작성합니다. 파일 생성과 출처는 길이 제한에서 제외됩니다.","The target applies to the reply body. File creation and source links are excluded."),wraplength=590,foreground=ui.MUTED).grid(row=3,column=0,columnspan=4,sticky="w",pady=6)
    ttk.Label(form,text=caption("장기 기억은 각 채팅의 ＋ 메뉴에서 관리합니다.","Manage memory separately in each chat using ＋."),foreground=ui.MUTED).pack(anchor="w",padx=14,pady=16)

    status=tk.StringVar()
    footer=ttk.Frame(win,padding=(14,6))
    footer.pack(side="bottom",fill="x",before=outer)
    ttk.Button(footer,text=caption("내보내기","Export"),command=s.exportprofile).pack(side="left")
    ttk.Button(footer,text=caption("불러오기","Import"),command=s.importprofile).pack(side="left",padx=6)
    ttk.Label(footer,textvariable=status).pack(side="left",padx=8)
    def save(rename=False):
        new_name=name.get().strip()
        if not 1<=len(new_name)<=64:
            status.set(t("이름을 1~64자로 입력하세요.","Name must be 1–64 characters."))
            name_field.focus_set()
            return
        if rename:
            s.profile["name"]=new_name
        else:
            s.profile.update(name=new_name,personality=tone.get().strip(),writing_style="" if writing.current()==0 else writing.get().strip()[:200],
                             sampling=tuple(SAMPLING)[max(0,sampling.current())],
                             reply_chars=CHAR_LIMITS[max(0,length.current())])
        s.savehistory()
        s.reload_profile_names()
        s.refresh_chat_picker()
        if s.page=="home":
            import studio26
            studio26.refresh_home(s)
        status.set(t("저장됨","Saved"))
    ttk.Button(header,text=caption("이름 바꾸기","Rename"),command=lambda:save(True)).grid(row=1,column=2,padx=(8,0),pady=(8,0))
    ttk.Button(footer,text=caption("변경 사항 저장","Save changes"),command=save,style="Accent.TButton").pack(side="right")
    def refresh():
        p=s.profile
        s.profile_form_id=p["id"]
        name.set(p["name"])
        tone.set(p.get("personality",""))
        writing.set(p.get("writing_style") or writing["values"][0])
        length.current(CHAR_LIMITS.index(reply_limit(p)))
        mode=p.get("sampling","default")
        sampling.current(tuple(SAMPLING).index(mode) if mode in SAMPLING else 0)
        status.set("")
    s.refresh_profile_form=refresh
    s.profilebox.bind("<<ComboboxSelected>>",s.switch)
    ui.bind_scroll(viewport)
    return win

