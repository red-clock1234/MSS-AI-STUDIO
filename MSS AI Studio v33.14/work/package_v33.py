from pathlib import Path
import ast, base64, io, re, zipfile
work=Path('work'); source=work/'v33'
archive=io.BytesIO()
paths=[]
for path in sorted(source.rglob('*')):
    if path.is_file() and path.name not in ('examples.py','pypdf.whl') and not {'__pycache__','profiles','doc_cache'}.intersection(path.relative_to(source).parts) and (path.suffix in ('.py','.html','.png','.ico','.whl','.dll','.c','.js','.otf') or path.name=='LICENSE'):
        paths.append(path)
import hashlib, json
manifest=source/'integrity.json'
manifest.write_text(json.dumps({p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}))
paths.append(manifest)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as bundle:
    for path in paths:
        if path.suffix=='.py':
            compile(path.read_bytes(),path.name,'exec')
        bundle.write(path,path.relative_to(source).as_posix())
setup=(work/'setup-v17.py').read_text(encoding='utf-8')
setup=re.sub(r'(?m)^PAYLOAD = .*$', 'PAYLOAD = "'+base64.b64encode(archive.getvalue()).decode()+'"',setup)
setup=setup.replace('MSS AI Studio v17','MSS AI Studio v33').replace('600x390','640x530')
a=setup.index('                        if name not in ("app.py"');b=setup.index('            else:',a)
setup=setup[:a]+'''                        file = Path(name)
                        target_file = dest / file
                        target_file.parent.mkdir(parents=True, exist_ok=True)
                        if target_file.is_file():
                            backup_file = backup / file
                            backup_file.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(target_file, backup_file)
                        target_file.write_bytes(z.read(name))
'''+setup[b:]
logo=base64.b64encode((source/'logo.png').read_bytes()).decode()
icon=base64.b64encode((source/'logo-icon.png').read_bytes()).decode()
old='ttk.Label(root,text="MSS AI Studio v33 설치",font=("Malgun Gothic",18,"bold")).pack(pady=12)'
assert old in setup
setup=setup.replace(old,f'logo = tk.PhotoImage(data="{logo}")\nlogo_icon = tk.PhotoImage(data="{icon}")\nroot.iconphoto(True, logo_icon)\nttk.Label(root,image=logo).pack(pady=(12, 7))')
setup=setup.replace('실행 환경과 학습 파일은 설치 후 앱 왼쪽 아래 설치에서 받으세요.', '설치가 끝나면 모델 탭에서 모델을 다운로드하세요.')
setup=setup.replace("def install():", (work/"rotation24.py").read_text(encoding="utf-8-sig")+"\n\ndef install():")
setup=setup.replace('text="0%"','text="0% · 예상 대기 시간 계산 중"').replace("    def update(s,n):", """    import time, math
    started = time.monotonic()
    def update(s,n):
        seconds = math.ceil((time.monotonic()-started)*(100-n)/max(n,1))
        label = "계산 중" if n <= 10 else ("00:00" if n == 100 else f"{max(1,seconds)//60:02d}:{max(1,seconds)%60:02d}")""").replace('str(n)+"% · 단계 진행률"', 'str(n)+"% · "+("예상 대기 시간 " if choice=="ko" else "Estimated time remaining ")+label')
setup=setup.replace('            update("설치 완료",100)', """            if updating:
                try: rotate_backups(dest)
                except OSError: pass
            update("설치 완료",100)""")
setup=setup.replace('실행 중인 프로그램을 먼저 종료하세요.', '코드 백업은 최근 3개를 유지합니다. 실행 중인 프로그램을 먼저 종료하세요.')
start=setup.index("target=tk.StringVar(")
setup=setup[:start]+(work/"detect24.py").read_text(encoding="utf-8-sig")+"\n"+setup[setup.index('legacy=tk.StringVar()',start):]
setup=setup.replace('status=tk.StringVar(value="설치 위치를 선택하세요.")','status=tk.StringVar(value="기존 바로가기의 설치 위치를 찾았습니다." if previous else "설치 위치를 선택하세요.")')
setup=setup.replace('    if updating:\n        if not messagebox.askyesno',"""    if updating:
        if old and old!=dest:
            messagebox.showwarning("설치 경로 확인", "기존 앱을 업데이트할 때는 첫 번째 설치 폴더에 기존 앱 경로를 지정하고 아래 가져오기 칸을 비워 주세요.")
            return
        if in_use(dest):
            messagebox.showwarning("앱 실행 중", f"저장 후 종료를 누른 다음 업데이트하세요.\\\\n{dest}")
            return
        if not messagebox.askyesno""".replace('\\\\n','\\n'))
setup=setup.replace('"기존 설치를 MSS AI Studio v33로 업데이트할까요?', 'f"다음 폴더를 MSS AI Studio v33으로 업데이트할까요?\\n{dest}')
setup=setup.replace('설치가 끝나면 모델 탭에서 모델을 다운로드하세요.', '업데이트할 때는 모델과 프로필이 있는 기존 설치 폴더를 선택하세요.')
setup=setup.replace('MSS AI Studio 설치를 완료했습니다. 바탕화면의 바로가기로 실행하세요."', 'MSS AI Studio v33 설치 완료\\n"+str(dest)+"\\n바탕화면의 바로가기로 실행하세요."')
setup=setup.replace('def choose(var):',(work/'installer_lang33.py').read_text(encoding='utf-8-sig')+'\n\ndef choose(var):')
setup=setup.replace('ttk.Label(root,text=label).pack','localized_widget(ttk.Label(root),label,"Install folder" if var is target else "Import previous installation (optional)").pack')
setup=setup.replace('ttk.Button(row,text="찾기",command=lambda v=var:choose(v)).pack','localized_widget(ttk.Button(row,command=lambda v=var:choose(v)),"찾기","Browse").pack')
setup=setup.replace('ttk.Label(root,text="업데이트할 때는 모델과 프로필이 있는 기존 설치 폴더를 선택하세요.").pack','localized_widget(ttk.Label(root,wraplength=600,justify="left"),"처음 설치한다면 기본 위치를 그대로 사용해도 됩니다. 업데이트하려면 위에 기존 설치 폴더를 지정하고 가져오기 칸은 비워 두세요.","For a new installation, keep the default location. To update, choose the existing installation in the first field and leave the import field blank.").pack')
setup=setup.replace('root.mainloop()', 'localized.append((btn,"설치 시작","Install"))\ntranslate()\nroot.mainloop()')
setup=setup.replace('    btn.configure(state="disabled")','    choice=T("ko","en")\n    selector.configure(state="disabled")\n    btn.configure(state="disabled")')
setup=setup.replace('btn.configure(state="normal")','btn.configure(state="normal"),selector.configure(state="readonly")')
setup=setup.replace('            update("바로가기 생성 중…",90)','            save_language(dest,choice)\n            update("바로가기 생성 중…",90)')
for ko,en in [
('설치 경로 확인','Check installation folder'),('기존 앱을 업데이트할 때는 첫 번째 설치 폴더에 기존 앱 경로를 지정하고 아래 가져오기 칸을 비워 주세요.','To update, select the existing app in the first field and leave the second blank.'),
('앱 실행 중','App running'),('자동 업데이트','Update'),('설치 시작','Install'),('선택한 폴더에 MSS AI Studio를 설치할까요?','Install MSS AI Studio in the selected folder?'),
('계산 중','estimating'),('프로그램 파일 설치 중…','Installing files…'),('기존 데이터 가져오는 중…','Importing data…'),('바로가기 생성 중…','Creating shortcut…'),('설치 완료','Installed'),('완료','Done'),('설치 상세 오류','Installation error'),('설치 오류: ','Installation error: '),('MSS AI Studio v33 설치 완료\\n','MSS AI Studio v33 installed\\n'),('\\n바탕화면의 바로가기로 실행하세요.','\\nUse your desktop shortcut to open the app.'),('\\n로그: ','\\nLog: ')]:
 a=setup.index('def install():')
 setup=setup[:a]+setup[a:].replace('"'+ko+'"','T("'+ko+'","'+en+'")')
setup=setup.replace('f"저장 후 종료를 누른 다음 업데이트하세요.\\n{dest}"','T("저장 후 종료를 누른 다음 업데이트하세요.","Save and exit before updating.")+f"\\n{dest}"')
setup=setup.replace('f"다음 폴더를 MSS AI Studio v33으로 업데이트할까요?', 'T(f"다음 폴더를 MSS AI Studio v33로 업데이트할까요?').replace('실행 중인 프로그램을 먼저 종료하세요."):return','실행 중인 프로그램을 먼저 종료하세요.",f"Update this installation to MSS AI Studio v33?\\n{dest}\\n\\nModels, profiles, data and the environment will be kept. Only the three latest code backups are retained.")):return')
setup=setup.replace('localized.append((btn,T("설치 시작","Install"),"Install"))','localized.append((btn,"설치 시작","Install"))')
setup=setup.replace('ttk.Label(root,image=logo).pack(pady=(12, 7))', 'ttk.Label(root,image=logo).pack(pady=(12, 7))\nlocalized_widget(ttk.Label(root,font=("Malgun Gothic",10,"bold")),"설치 후 홈에서 첫 채팅을 준비할 수 있어요.","After installation, open Home to set up your first chat.").pack(pady=(0,10))')
setup=setup.replace('command=install);btn.pack(pady=5)','command=install,padding=(22,6));btn.pack(pady=7)')
setup = setup.replace('MSS AI Studio v33', 'MSS AI Studio v33.14')
setup = setup.replace('$l.Save()', "$l.IconLocation=(Join-Path $env:MYAI_TARGET 'studio.ico')+',0';$l.Save()")
import runpy
catalog_data=runpy.run_path(str(source/"catalog.py"))
picks=catalog_data["PICKS"]
options={name:(data[2],data[3]) for name,data in picks.items()}
controls="MODEL_NAMES="+repr({v:k for k,v in catalog_data["TITLES"].items()})+"\nMODEL_OPTIONS="+repr(options)+"\n"+(work/"installer_options.py").read_text(encoding="utf-8")+"\n"
setup=setup.replace("640x530","690x675")
setup=setup.replace('ttk.Label(root,textvariable=status',controls+'ttk.Label(root,textvariable=status')
setup=setup.replace('    choice=T("ko","en")','    selection=selection_for_install()\n    stop.clear()\n    lock_choices(True)\n    choice=T("ko","en")')

a=setup.index('            update(T("설치 완료"')
b=setup.index('        except Exception as e:',a)
complete=setup[a:b]
setup=setup[:a]+"""            def complete():
"""+''.join("    "+line for line in complete.splitlines(True))+"""            try:
                install_extras(dest,selection,choice)
            except Exception as exc:
                root.after(0,lambda msg=str(exc):pending_extras(dest,selection,choice,msg,complete))
                return
            complete()
"""+setup[b:]
setup=setup.replace('btn.configure(state="normal"),selector.configure','lock_choices(False),btn.configure(state="normal"),selector.configure')
setup=setup.replace('translate()\nroot.mainloop()',"""translate()
root.update_idletasks()
root.geometry(f"{min(root.winfo_screenwidth()-30,max(690,root.winfo_reqwidth()+10))}x{min(root.winfo_screenheight()-80,root.winfo_reqheight()+24)}")
root.mainloop()""")

# Mark a stage complete only when all its work has succeeded. Retrying the
# shortcut or importing old data must not create a second code backup.
import textwrap
a=setup.index('    def worker():')
b=setup.index('            update(T("프로그램 파일',a)
stages=[b,setup.index('            update(T("기존 데이터',b),
        setup.index('            save_language(dest,choice)',b),
        setup.index('            def complete():',b)]
phases=""
for i,(left,right) in enumerate(zip(stages,stages[1:])):
    phases+=f"            if completed[0]<={i}:\n"+textwrap.indent(setup[left:right],"    ")+f"                completed[0]={i+1}\n"
setup=setup[:a]+"""    completed=[0]
    def failed(msg):
        if not in_use(dest) and messagebox.askretrycancel(T("설치 오류","Installation error"),
                msg[-750:]+"\\n\\n"+T("실패한 단계부터 다시 시도할까요?","Retry from the failed step?")):
            stop.clear()
            threading.Thread(target=worker,daemon=True).start()
        else:
            lock_choices(False)
            btn.configure(state="normal")
            status.set(T("설치가 중단되었습니다.","Installation interrupted."))
"""+setup[a:b]+phases+setup[stages[-1]:]
a=setup.index("            root.after(0,lambda:(status.set(T(",setup.index("            log=Path(target.get())"))
b=setup.index("    threading.Thread(target=worker",a)
setup=setup[:a]+"            root.after(0,lambda:failed(msg))\n"+setup[b:]
setup=setup.replace('log=Path(target.get())/','log=dest/')
setup=setup.replace('btn.pack(pady=7)','btn.pack(side="bottom",pady=7,before=bundle)')
ast.parse(setup)
(work/'setup-v33.14.py').write_text(setup,encoding='utf-8')
launcher=(work/'Launcher-v17.cs').read_text(encoding='utf-8-sig').replace('MSS AI Studio v17','MSS AI Studio v33.14')
launcher=launcher.replace('string python=Probe("py.exe","-3");','string python=Probe("py.exe","-3.13");if(python==null)python=Probe("py.exe","-3");')
(work/'Launcher-v33.14.cs').write_text(launcher,encoding='utf-8-sig')




