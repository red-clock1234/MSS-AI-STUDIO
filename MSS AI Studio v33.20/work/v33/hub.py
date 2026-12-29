"""Catalog detail pane and opt-in installation plans."""
import re,os,threading,queue,webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import app,catalog,studio26,disclosures
from knowledge import t
from language import tr
from inline import Panel,Switch,Messages

icons=dict(zip(catalog.PURPOSES,['◌','</>','🧠','✦','✎']))
marks={'Gemma':'google','DeepSeek':'deepseek','Qwen':'qwen','QwQ':'qwen','Phi':'microsoft','Mistral':'mistral','Devstral':'mistral','GLM':'zhipu','Command R':'cohere','Llama':'meta','Hermes':'nousresearch','Seed':'bytedance','SmolLM2':'huggingface'}
def logo(s,name,large=False):
    brand=catalog.brand(name)
    key=marks.get(brand)
    if key is None:return ""
    if key not in s.marks:
        src=tk.PhotoImage(file=Path(__file__).parent/'marks'/(key+'.png'))
        s.marks[key]=[src.subsample(max(1,src.width()//size)) for size in (22,44)]
    return s.marks[key][int(large)]

def inspect_gpu():
    try:
        line=app.run_hidden(["nvidia-smi","--query-gpu=name,memory.free,memory.total","--format=csv,noheader,nounits"],
              capture_output=True,text=True,timeout=5,check=True).stdout.splitlines()[0]
        name,free,total=line.rsplit(",",2)
        return name,int(free),int(total)
    except Exception:return None

def gpu_label(gpu,size,kv):
    if not gpu or not size:return t("GPU 여유 메모리 확인 불가","GPU memory unavailable")
    model,free,total=gpu
    if not isinstance(kv,(int,float)):
        verdict=t("GPU 적재 가능성 있음","May fit") if free>size/1048576+768 else t("GPU 단독 실행 어려움","Unlikely to fit")
        return f"{model} · {verdict}\n"+t(f"여유 {free/1024:.1f} GiB · KV 캐시 실측 필요",f"{free/1024:.1f} GiB free · KV unknown")
    need=size/1048576+2*kv+768
    if need<=free:status=t("GPU에 전체 적재 가능 예상","Likely fits GPU")
    elif need<=total:status=t("현재 여유 VRAM 부족","Free more VRAM")
    else:status=t("CPU 분할 실행 필요 예상","Likely needs CPU offload")
    return f"{model} · {status}\n"+t(f"대화 4K 기준 약 {need/1024:.1f} GiB 필요 · 여유 {free/1024:.1f} GiB",f"Chat 4K · ~{need/1024:.1f} GiB needed · {free/1024:.1f} GiB free")

def detail(s,parent):
    import studio_ui as ui
    s.marks={}
    s.free_gpu=None
    right=ttk.Frame(parent,padding=(12,0,0,0))
    right.place(relx=.48,rely=0,relwidth=.52,relheight=1)
    viewport,p=ui.scroll_area(right)
    s.detail_scroll=viewport
    head=ttk.Frame(p)
    head.pack(fill='x',pady=4)
    s.badge=tk.Label(head,bg=ui.WHITE,fg=ui.MINT,font=(ui.FACE,16,"bold"))
    s.badge.pack(side='left',padx=(0,8))
    s.model_title=ttk.Label(head,font=(ui.FACE,13,'bold'),wraplength=235)
    s.model_title.pack(side='left')
    s.repo=ttk.Label(p,foreground=ui.MUTED,wraplength=290)
    s.repo.pack(anchor='w')
    row=ttk.Frame(p);row.pack(fill='x',pady=(6,8))
    def open_repo():
        name=s.family.get()
        if name:webbrowser.open("https://huggingface.co/"+app.MODEL_SOURCES[name][0])
    ttk.Button(row,text=t("웹에서 열기 ↗","Open online ↗"),command=open_repo,style='Quiet.TButton').pack(side="left")
    ttk.Button(row,text=t("저장 폴더 ↗","Open folder ↗"),command=lambda:os.startfile(str(app.ROOT/"models") if (app.ROOT/"models").is_dir() else str(app.ROOT)),style="Quiet.TButton").pack(side='right')
    s.model_license=ttk.Button(p,style="Quiet.TButton")
    card=tk.Frame(p,bg=ui.SIDE,padx=11,pady=10)
    card.pack(fill="x")
    s.gpu_note=tk.Label(card,justify="left",fg=ui.MINT if ui.WHITE=='#ffffff' else '#81dfc4',bg=ui.SIDE,wraplength=290,font=(ui.FACE,10,"bold"))
    s.gpu_note.pack(anchor='w')
    s.get_model=ttk.Button(card,command=s.download)
    s.get_model.pack(fill='x',pady=(9,4))
    fields=[]
    def paragraph(parent,var,color):
        widget=tk.Label(parent,textvariable=var,bg=parent.cget("bg") if parent==card else ui.WHITE,fg=color,justify="left",wraplength=295)
        widget.pack(anchor="w",pady=3)
        fields.append(widget)
    s.location=tk.StringVar()
    s.desc=tk.StringVar()
    paragraph(card,s.location,ui.MUTED)
    paragraph(p,s.desc,ui.INK)
    paragraph(p,s.spec,ui.MUTED)
    paragraph(p,s.model_readiness,ui.INK)
    def fit(e):
        for w in fields+[s.gpu_note,s.repo,s.model_title]:
            width=max(100,e.width-(68 if w==s.model_title else 27))
            if int(w.cget("wraplength"))!=width:w.configure(wraplength=width)
    p.bind("<Configure>",fit,add="+")
    ui.bind_scroll(viewport)
    def later(ms,fn):
        viewport.gpu_timer=viewport.after(ms,fn)
    viewport.bind("<Destroy>",lambda e:viewport.after_cancel(viewport.gpu_timer),add="+")
    def check():
        if not viewport.winfo_exists():return
        if not viewport.winfo_ismapped():later(1200,check);return
        answers=queue.Queue()
        threading.Thread(target=lambda:answers.put(inspect_gpu()),daemon=True).start()
        def finish():
            if answers.empty():later(100,finish);return
            s.free_gpu=answers.get()
            update(s)
            later(6500,check)
        finish()
    later(350,check)

def update(s):
    name=s.family.get()
    s.model_title.configure(text=catalog.TITLES.get(name,name))
    terms=disclosures.MODEL_LICENSES.get(name)
    if terms:
        s.model_license.configure(text=t("모델 라이선스","Model license")+" · "+terms["name"],
                                  command=lambda url=terms["url"]:webbrowser.open(url))
        if not s.model_license.winfo_manager():
            s.model_license.pack(anchor="w",before=s.gpu_note.master,pady=(0,6))
    else:s.model_license.pack_forget()
    s.repo.configure(text=app.MODEL_SOURCES[name][0] if name else "")
    s.badge.configure(image=logo(s,name,True) if name else "",text=name[:2] if name else "")
    s.location.set(t("다운로드 위치\n","Download location\n")+str(app.ROOT/"models") if name else "")
    s.desc.set("")
    s.gpu_note.configure(text="")
    s.get_model.configure(text=t("↓ 다운로드","↓ Download"))
    if name not in catalog.PICKS:return
    _,role,size,weights,score,url=catalog.PICKS[name]
    if s.purpose.get() in catalog.ROLES[name]:role=s.purpose.get()
    descriptions=[
        t("질문에 답하고 앞 대화의 맥락을 이어갑니다.","Questions, answers and follow-up conversations."),
        t("코드 작성, 오류 원인 분석과 함수 설명에 사용합니다.","Write, debug and explain code."),
        t("수학 문제와 여러 조건을 비교하는 질문에 사용합니다.","Solve math and multi-step problems."),
        t("문서 요약, 번역, 정보 정리 등 여러 작업에 사용합니다.","Summarize, translate and organize information."),
        t("초안을 작성하고 문장과 말투를 다듬습니다.","Draft, rewrite and adjust tone.")]
    file=app.MODEL_SOURCES[name][1]
    quant=re.search(r"(?:IQ|Q)\d[\w_]*",file,re.I)
    tag=quant.group(0) if quant else "MXFP4" if "MXFP4" in file else "GGUF"
    about=descriptions[catalog.PURPOSES.index(role)]
    if "Distill-" in name:
        about=t("DeepSeek R1의 추론 방식을 학습한 ","Distilled from DeepSeek R1 into ")+name.split("Distill-")[-1]+". "+about
    elif "Coder" in name:
        about=t("코드에 맞춘 ","Code-focused ")+name.split("-Coder")[0]+". "+about
    elif "Thinking" in name:
        about=t("답을 내기 전에 풀이 단계를 생성합니다.","Generates reasoning steps before the final answer.")
    s.desc.set("  ·  ".join(icons[p]+" "+tr(p) for p in catalog.ROLES[name])+"   ·   "+catalog.brand(name)+"   ·   "+tag+"\n"+about)
    selected=[s.variantkeys[i] for i in s.choices.curselection()]
    sizes=[app.VARIANT_SIZES.get(k,0) for k in selected] or [size]
    amount=f"{sum(sizes)/1e9:.2f} GB" if all(sizes) else "—"
    s.get_model.configure(text=t("↓ 다운로드 옵션 · 대화용 ","↓ Downloads · Chat ")+amount)
    s.gpu_note.configure(text=gpu_label(s.free_gpu,max(sizes) if all(sizes) else 0,catalog.KV_MIB[name]))

def missing(plan):
    if not isinstance(plan,dict):return []
    name=plan.get("model")
    if name and name not in catalog.PICKS:raise ValueError("Unknown model")
    tasks=[]
    if plan.get("runtime",plan.get("chat")) and not app.runtime_ready():tasks.append(("GGUF",app.runtime))
    if name and plan.get("chat"):
        if not app.gguf_present(name):
            tasks.append((name+" GGUF",lambda:app.fetch_batch([name])))
    if plan.get("environment",plan.get("train")):
        # Validate CUDA even if previous installation left package folders behind.
        tasks.append(("CUDA · PyTorch · Unsloth",lambda:app.trainenv(accelerated=True)))
    if name and plan.get("train") and app.missing_training_model_files(model=name):
        tasks.append((name+" · "+t("학습","Training"),lambda:app.download_training_model(name)))
    return tasks

