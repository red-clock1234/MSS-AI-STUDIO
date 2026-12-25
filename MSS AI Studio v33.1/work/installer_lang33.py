import json
try:
    old_language=json.loads((Path(target.get())/"language.json").read_text(encoding='utf8'))
except (OSError,ValueError):
    old_language={}
lang=tk.StringVar(value="English" if old_language.get('ui')=='en' else '한국어')
def T(ko,en):
    return en if lang.get()=="English" else ko
def translate(event=None):
    root.title(T('MSS AI Studio v33 설치','Install MSS AI Studio v33'))
    for label,ko,en in localized:
        label.configure(text=T(ko,en))
    status.set(T('기존 바로가기의 설치 위치를 찾았습니다.','Found the installation used by your desktop shortcut.') if previous else T('설치 위치를 선택하세요.','Choose where to install MSS AI Studio.'))
    percent_label.configure(text=T('0% · 예상 대기 시간 계산 중','0% · Estimated time remaining · estimating'))
def save_language(dest,choice):
    path=dest/'language.json'
    try: data=json.loads(path.read_text(encoding='utf8'))
    except (OSError,ValueError): data={}
    data['ui']=choice
    data.setdefault('reply',choice)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data),encoding='utf8')
    temp.replace(path)
localized=[]
def localized_widget(widget,ko,en):
    localized.append((widget,ko,en))
    return widget
language_bar=ttk.Frame(root)
language_bar.place(relx=1,x=-12,y=10,anchor='ne')
globe=tk.Canvas(language_bar,width=21,height=21,highlightthickness=0)
for x in (2,6):
    globe.create_oval(x,2,20-x,19,outline="#176953",width=1)
for y in (7,13):
    globe.create_line(3,y,17,y,fill="#176953")
globe.pack(side="left",padx=4)
selector=ttk.Combobox(language_bar,state='readonly',textvariable=lang,values=['한국어','English'],width=12)
selector.pack(side='left')
selector.bind('<<ComboboxSelected>>',translate)

