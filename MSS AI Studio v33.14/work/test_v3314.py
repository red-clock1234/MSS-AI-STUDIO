
from pathlib import Path
import json,queue,sys,tempfile,time,tkinter as tk
from tkinter import ttk
from unittest.mock import Mock,patch
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/"v33"))
import app,connections,core,desktop,knowledge,mcp_auth,mcp_chat,mcp_runtime,mcp_secrets,profile_app,reply_box,studio26

def walk(w,cls):
    for child in w.winfo_children():
        if isinstance(child,cls):yield child
        yield from walk(child,cls)

notion=connections.NOTION_URL
with tempfile.TemporaryDirectory(dir=work) as path:
    base=Path(path)
    app.ROOT=core.ROOT=desktop.ROOT=base
    core.DATA=base/"data/train.jsonl"
    app.trained_file=base/"trained.json"
    profile_app.FOLDER=base/"profiles"
    profile_app.FOLDER.mkdir()
    studio26.save_prefs({"preload":False})
    profile_app.save_profile({"id":"c"*32,"name":"fixture","messages":[],"mcp_connected":[notion],"skills":{"짧게":{"text":"간단히 작성"}}})
    root=tk.Tk()
    failures=[]
    root.report_callback_exception=lambda *args:failures.append(args)
    s=desktop.Studio(root)
    root.after_cancel(s.update_timer)
    root.geometry("980x680+5000+5000")
    s.show_page("mcp")
    root.update()
    page=s.pages["mcp"]
    assert len([b for b in walk(page,ttk.Button) if b.cget("text") in ("연결","옵션")])==112
    assert s.mcp_state_labels[s.profile["id"],notion].get()=="연결됨"
    names=[o.cget("text") for o in walk(page,ttk.Label)]
    assert next(i for i,x in enumerate(names) if "Notion  ·" in x)<next(i for i,x in enumerate(names) if "GitLab  ·" in x)
    s.show_page("chat")
    root.update()
    s.draft_text.set("@")
    s.prompt.mark_set("insert","end-1c")
    root.update()
    assert set(s.skill_picker.matches)=={"짧게","MCP: Notion"},s.skill_picker.matches
    s.draft_text.set("@노션")
    s.prompt.mark_set("insert","end-1c")
    root.update()
    assert s.skill_picker.matches==["MCP: Notion"]
    s.skill_picker.enter()
    root.update()
    assert s.prompt.tag_ranges("mention")
    s.proc=Mock()
    s.proc.poll.return_value=None
    s.running_model=s.model.get()
    s.draft_text.set("@Notion @짧게 새 페이지를 만들어줘")
    with patch.object(s.ws,"answer",side_effect=s.savehistory):s.send()
    s.proc=None
    assert s.history[-1]["skill_names"]==["짧게"] and s.history[-1]["mcp_key"]==notion
    s.loadchat()
    root.update()
    assert any("@짧게" in w.cget("text") and "@Notion" in w.cget("text") for w in walk(s.messages,tk.Label))
    s.profile["reasoning_override"]={"base":"medium","high":"max"}
    s.reasoning_mode.set(False)
    assert (s.reasoning_budget(),s.reasoning_duration())==(256,7)
    s.reasoning_mode.set(True)
    assert (s.reasoning_budget(),s.reasoning_duration())==(1408,60)
    reply_box.show_formats(root,"<?xml version=\"1.0\"?><item>Hi</item>")
    root.update()
    modal=root.grab_current()
    assert next(walk(modal,ttk.Combobox)).get()=="XML"
    assert any(w.cget("bg")==desktop.design.colors.surface_hover for w in walk(modal,tk.Text) if w.winfo_ismapped())
    assert not failures,failures
    s.finish_close()

page="aabbccdd-1234-5678-abcd-0123456789ab"
client=Mock()
client.call.side_effect=[json.dumps({"results":[{"title":"memory","id":page}]}),
                         '{"pages":[{"url":"https://www.notion.so/New-aabbccdd12345678abcd0123456789ab"}]}']
tool=lambda **props:{"inputSchema":{"type":"object","properties":props}}
tools={"notion-create-pages":tool(parent={"type":"object"},pages={"type":"array"}),
       "notion-search":tool(query={"type":"string"})}
service=mcp_chat.Service("user",notion,"Notion",None,(client,tools))
fake=Mock(events=queue.Queue())
with patch.object(mcp_runtime,"enabled",return_value=True),patch.object(knowledge,"respond",return_value=
        '{"tool":"notion-create-pages","arguments":{"parent":{"page_id":"memory"},"pages":[{"properties":{"title":"New"},"content":"본문"}]}}'):
    result=mcp_chat.result_for_chat(fake,knowledge.Generation(),service,"memory 아래에 새 페이지를 만들어줘",("a","b"),explicit=True)
assert isinstance(result,mcp_chat.Published) and "Notion에서 열기" in result.message
assert client.call.call_args_list[0].args==("notion-search",{"query":"memory"})
assert client.call.call_args.args[1]["parent"]["page_id"]==page
assert all(kind!="mcp_approve" for kind,_ in fake.events.queue)
assert not mcp_chat.search_page_id({"results":[{"title":"memory","id":page},{"title":"memory","id":"11111111-1111-1111-1111-111111111111"}]},"memory")

store={}
google=next(iter(mcp_auth.GOOGLE_SCOPES))
oauth={"token":"access","auth":"oauth","refresh_token":"refresh","client_id":"client","resource":google}
with patch.object(connections.Client,"connect",return_value={"list_messages":{}}),patch.object(mcp_secrets,"read",side_effect=lambda *_:dict(store)),patch.object(mcp_secrets,"write",side_effect=lambda *args:store.update(args[-1])),patch.object(mcp_auth,"authorize",return_value=oauth) as login:
    assert connections.RememberedClient("u",google).login("client","secret")
    assert connections.RememberedClient("u",google).login(interactive=False)
    assert store["refresh_token"]=="refresh" and login.call_count==1

class SSE:
    status=200
    def __init__(self,slow):self.slow=slow
    def __iter__(self):
        if self.slow:
            yield b'data: {"choices":[{"delta":{"reasoning_content":"thinking"}}]}\n'
            time.sleep(.12)
            raise OSError("closed")
        yield b'data: {"choices":[{"delta":{"content":"Done"}}]}\n'
        yield b'data: [DONE]\n'
first=Mock()
second=Mock()
first.getresponse.return_value=SSE(True)
second.getresponse.return_value=SSE(False)
run=knowledge.Generation()
run.thinking_seconds=.03
run.thinking_tokens=128
with patch.object(knowledge.http.client,"HTTPConnection",side_effect=[first,second]):
    assert knowledge.complete(run,[{"role":"user","content":"Q"}],limit=500,enable_thinking=True)=="Done"
    first.sock.shutdown.assert_called_once()
    assert json.loads(second.request.call_args.args[2])["reasoning_budget_tokens"]==0
print("PASS 112 catalog items, remembered badge, connected-only @, blue mentions, reasoning time/fallback, XML panel, Notion name resolution, Google token reuse")

