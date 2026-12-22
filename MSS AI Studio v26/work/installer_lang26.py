import json
try:
    old_language=json.loads((Path(target.get())/"language.json").read_text(encoding='utf8'))
except (OSError,ValueError):
    old_language={}
lang=tk.StringVar(value="English" if old_language.get('ui')=='en' else '한국어')
def T(ko,en):
    return en if lang.get()=="English" else ko
def translate(event=None):
    root.title(T('MSS AI Studio v26 설치','Install MSS AI Studio v26'))
    for label,ko,en in localized:
        label.configure(text=T(ko,en))
    status.set(T('기존 바로가기의 설치 위치를 찾았습니다.','Found the installation used by your desktop shortcut.') if previous else T('설치 위치를 선택하세요.','Choose where to install MSS AI Studio.'))
    percent_label.configure(text=T('0% · ETA 계산 중','0% · ETA estimating'))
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
selector=ttk.Combobox(root,state='readonly',textvariable=lang,values=['한국어','English'],width=12)
selector.place(relx=1,x=-15,y=10,anchor='ne')
selector.bind('<<ComboboxSelected>>',translate)

