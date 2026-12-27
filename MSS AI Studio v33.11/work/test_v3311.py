from pathlib import Path
import json,queue,sys,tempfile,time,tkinter as tk
from tkinter import ttk
from unittest.mock import patch,Mock
from urllib.error import HTTPError
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/"v33"))
import app,core,desktop,profile_app,studio26,connections,mcp_chat,mcp_auth,mcp_secrets,knowledge,workspace,chat_files,inline

def walk(w,type_):
    for ch in w.winfo_children():
        if isinstance(ch,type_):yield ch
        yield from walk(ch,type_)

def click(w,label):
    next(b for b in walk(w,ttk.Button) if b.cget("text")==label).invoke()

def wait(root,condition):
    deadline=time.monotonic()+5
    while not condition() and time.monotonic()<deadline:
        root.update()
        time.sleep(.02)
    assert condition()

with tempfile.TemporaryDirectory(dir=work) as folder:
    base=Path(folder)
    app.ROOT=desktop.ROOT=core.ROOT=base
    core.DATA=base/"data/train.jsonl"
    app.trained_file=base/"trained.json"
    profile_app.FOLDER=base/"profiles"
    profile_app.FOLDER.mkdir()
    profile_app.save_profile(dict(id="b"*32,name="test",messages=[]))
    (base/"models").mkdir()
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    s=desktop.Studio(root)
    root.after_cancel(s.update_timer)
    root.geometry("1140x760+5000+5000")
    s.show_page("chat")
    root.update()
    s.profile["skills"]={"번역":{"text":"Translate"},"번역 요약":{"text":"Summarize translation"}}
    s.profile["ui_review_skill_added"]=True
    s.prompt.insert("insert","앞 @번")
    root.update()
    assert set(s.skill_picker.matches)==set(s.profile["skills"])
    assert s.skill_picker.panel.winfo_ismapped()
    assert s.skill_picker.panel.winfo_y()<s.composer.winfo_y()
    s.skill_picker.move(1)
    s.skill_picker.enter()
    assert s.prompt.get()=='앞 @"번역 요약" '
    s.draft_text.set("")
    # Toggling storage keeps both datasets intact, even across files.
    s.show_page("data")
    s.persist([{"question":"통합","answer":"통합 답"}])
    studio26.save_prefs({"data_mode":"model","data_model":"Qwen3.5-9B"})
    s.refresh_datasets()
    assert s.dataset_model=="Qwen3.5-9B" and not s.rows and s.dataset_path!=core.DATA
    s.persist([{"question":"모델","answer":"모델 답"}])
    original=s.dataset_path
    studio26.save_prefs({"data_mode":"model","data_model":"Qwen3.8-27B"})
    s.refresh_datasets()
    assert not s.rows and s.dataset_path!=original
    studio26.save_prefs({"data_mode":"unified"})
    s.refresh_datasets()
    assert [r["question"] for r in s.rows]==["통합"]
    assert core.rows(original)[0]["question"]=="모델"
    assert s.reasoning_budget()==128
    s.toggle_thinking()
    assert s.reasoning_budget()==512
    # Project scope is shared only with chats in the same folder.
    s.show_page("chat")
    s.profile["folder"]="새 프로젝트"
    s.profile["project_refs"]={"새 프로젝트":{"source.txt":"Original"},"Other":{"hidden.txt":"Hidden"}}
    s.ws.settings(reference_manager=True)
    root.update()
    layer=root.grab_current()
    picker=next(box for box in walk(layer,ttk.Combobox) if any("프로젝트" in item for item in box["values"]))
    picker.current(1)
    picker.event_generate("<<ComboboxSelected>>")
    root.update()
    listing=next(box for box in walk(layer,tk.Listbox))
    listing.selection_set(0)
    click(layer,"보기·수정")
    root.update()
    edit=root.grab_current()
    body=next(walk(edit,tk.Text))
    body.delete("1.0","end");body.insert("1.0","Updated")
    click(edit,"수정 저장")
    click(layer,"저장 및 적용")
    assert workspace.reference_documents(s.profile)=={"프로젝트 · source.txt":"Updated"}
    # File action adds documents without opening the reference editor.
    path=base/"example.txt"
    path.write_text("첨부 파일",encoding="utf8")
    with patch.object(chat_files.filedialog,"askopenfilenames",return_value=[str(path)]),patch.object(inline.Messages,"askyesno",return_value=True):
        chat_files.attach(s)
        wait(root,lambda:not s.busy)
    assert root.grab_current() is None and "example.txt" in s.profile["documents"]
    def captions():
        return [widget.cget("text") or root.getvar(widget.cget("textvariable"))
                for widget in [*walk(s.chat,tk.Label),*walk(s.composer,ttk.Button)]
                if widget.winfo_ismapped() and (widget.cget("text") or widget.cget("textvariable"))]
    assert any("example.txt" in value for value in captions())
    s.new_chat()
    root.update()
    assert not any("example.txt" in value for value in captions())
    s.change_chat(-1)
    root.update()
    assert chat_files.pending(s.profile)==["example.txt"]
    assert any("example.txt" in value for value in captions())
    old_proc=s.proc
    s.proc=Mock()
    s.proc.poll.return_value=None
    s.running_model=s.model.get()
    with patch.object(s.ws,"answer",side_effect=s.savehistory):
        s.draft_text.set("첨부 문서를 요약해 줘")
        s.send()
    s.proc=old_proc
    assert s.history[-1]["attachments"]==["example.txt"] and not chat_files.pending(s.profile)
    s.profile=profile_app.profiles()[0]
    s.loadchat()
    root.update()
    assert any("example.txt" in value for value in captions())
    extra=base/"dragged.txt"
    extra.write_text("끌어 놓은 파일",encoding="utf8")
    with patch.object(chat_files.filedialog,"askopenfilenames",side_effect=AssertionError("drop opened picker")),patch.object(inline.Messages,"askyesno",return_value=True):
        s.ws.docs_drop([str(extra)])
        wait(root,lambda:not s.busy)
    root.update()
    assert chat_files.pending(s.profile)==["dragged.txt"]
    assert any("dragged.txt" in value for value in captions())
    assert not errors,errors
    s.finish_close()

# Auth test uses a provider response with expiring tokens and a rotated refresh token.
url="https://mcp.notion.com/mcp"
store={}
def rpc(self,method,params,notify=False):
    header=self.headers.get("Authorization")
    if header not in ("Bearer first","Bearer renewed"):
        raise HTTPError(url,401,"Sign in",{},None)
    if method=="initialize":return {"protocolVersion":"2025-06-18"}
    if method=="tools/list":return {"tools":[{"name":"search","inputSchema":{}}]}
    return None
record={"auth":"oauth","token":"first","refresh_token":"rotate","token_endpoint":"https://issuer.example/token",
        "client_id":"id","resource":url,"expires_at":time.time()+60}
with patch.object(mcp_secrets,"read",side_effect=lambda *args:dict(store)),patch.object(mcp_secrets,"write",side_effect=lambda *args:store.update(args[-1])),patch.object(connections.Client,"rpc",rpc),patch.object(mcp_auth,"authorize",return_value=record) as browser:
    first=connections.RememberedClient("sample",url)
    assert "search" in first.login() and browser.call_count==1
    assert "search" in connections.RememberedClient("sample",url).login(interactive=False) and browser.call_count==1
    store["expires_at"]=0.1
    with patch.object(mcp_auth,"exchange",return_value={"access_token":"renewed","refresh_token":"next","expires_in":3600}) as renew:
        assert "search" in connections.RememberedClient("sample",url).login(interactive=False)
        assert renew.call_args.args[2]["grant_type"]=="refresh_token"
        assert store["refresh_token"]=="next"
    assert browser.call_count==1
# Natural-language planner chooses an allowlisted read-only action and passes only its arguments.
tools={"search":{"annotations":{"readOnlyHint":True},"inputSchema":{"required":["query"]}},
       "delete":{"annotations":{"readOnlyHint":False},"inputSchema":{"required":["id"]}}}
client=Mock()
client.call.return_value="프로젝트 기록"
fake=Mock(events=queue.Queue())
service=mcp_chat.Service("sample",url,"Notion",None,(client,tools))
with patch.object(mcp_chat.mcp_runtime,"enabled",return_value=True),patch.object(knowledge,"respond",return_value='{"tool":"search","arguments":{"query":"프로젝트"}}'):
    result=mcp_chat.result_for_chat(fake,knowledge.Generation("test"),service,"노션에서 프로젝트 찾아줘",("sample","room"))
    assert "프로젝트 기록" in result
    client.call.assert_called_once_with("search",{"query":"프로젝트"})
    assert not mcp_chat.safe_query("delete",tools["delete"])
print("PASS @ menu, separate datasets, reasoning defaults, project edit, direct attachment, OAuth restore/refresh, natural language MCP")

