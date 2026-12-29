"""Local document search, explicit web lookups and streamed llama.cpp requests."""
import http.client
import json
import math
from pathlib import Path
import re
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from language import preferences

def t(ko, en):
    return en if preferences["ui"] == "en" else ko


def read_doc(path):
    from doc_reader import read
    return read(Path(path))

def terms(text):
    for word in re.findall(r"\w+", text.casefold()):
        yield word
        if re.search("[가-힣]", word):
            for i in range(len(word)-1):
                yield word[i:i+2]


def snippets(docs, query):
    from retrieval import search
    return search(docs, query)


def search(query):
    url = "https://www.bing.com/search?" + urllib.parse.urlencode({"format":"rss","q":query})
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 MSS-AI-Studio/25"})
    with urllib.request.urlopen(req, timeout=12) as response:
        rss = ET.fromstring(response.read(2_000_000))
    results = []
    for node in rss.findall(".//item"):
        link = node.findtext("link", "")
        if urllib.parse.urlsplit(link).scheme in ("http", "https"):
            text = node.findtext("title", "") + " " + node.findtext("description", "")
            results.append((link, text[:340]))
    if not results:
        raise ValueError(t("웹 검색 결과가 없습니다.", "No web results found."))
    return results[:3]


class Stopped(Exception):
    pass


SAMPLING = {
    "default": {},
    "precise": dict(temperature=0.2,top_p=0.85,repeat_penalty=1.1),
    "balanced": dict(temperature=0.65,top_p=0.92,repeat_penalty=1.1),
    "creative": dict(temperature=0.95,top_p=0.97,repeat_penalty=1.12),
}

CHAR_LIMITS=(0,30,50,75,100,150,200,300,350,500,650,850,1000,1500,2000,2500,3000,4000,5000)

def reply_limit(profile):
    n=profile.get("reply_chars",0)
    return n if n in CHAR_LIMITS else 0

def output_budget(run,profile,reasoning):
    run.characters=reply_limit(profile)
    if not run.characters:
        return profile.get("length",512) if profile.get("length") in (192,512,1024) else 512
    return min(2048,max(96,run.characters*2)+(768 if reasoning else 0))

def length_rule(cap):
    detail=("Give just the answer, in one short sentence or phrase." if cap<=75 else
            "Use a concise answer with only essential context." if cap<=350 else
            "Develop the explanation with concrete examples where useful." if cap<1500 else
            "For open-ended requests, develop the topic in sections with relevant examples and detail.")
    return (f"Target {int(cap*.8)} to {cap} visible characters including spaces. {detail} "
            "Finish within the limit. Do not pad short factual answers or mention these instructions.")

def finish_reply(text,limit):
    text=visible_answer(text)
    if not limit or len(text)<limit:return text
    value=text[:limit].rstrip()
    if len(text)==limit and value.endswith((".","!","?","。","！","？","…","~","다","요",chr(96))):return value
    stops=list(re.finditer(r"[.!?。！？](?=\s|$)|\n",value))
    if stops and stops[-1].end()>=limit*.55:return value[:stops[-1].end()].rstrip()
    if len(text)==limit and len(value)<limit:return value
    return value[:limit-1].rstrip()+"…"

def visible_answer(value,limit=0):
    # Most servers return reasoning_content separately. Some templates inline it.
    if value.lstrip().startswith("<think>"):
        value=value.partition("</think>")[2].lstrip()
    return value[:limit] if limit else value

def memory_context(memory,query):
    if len(memory)<=900:return memory
    words=lambda text:set(re.findall(r"\w{2,}",text.casefold()))
    tokens=words(query)
    parts=[line[i:i+300] for line in memory.splitlines() for i in range(0,len(line),300)]
    ranked=sorted(range(len(parts)),key=lambda i:(len(tokens&words(parts[i])),i),reverse=True)
    chosen=[]
    size=0
    for i in ranked:
        if size+len(parts[i])<=900:
            chosen.append(i)
            size+=len(parts[i])
        if size>=900:break
    return "\n".join(parts[i] for i in sorted(chosen))

class ThinkingTimedOut(Exception):
    pass


class Generation:
    def __init__(self,model=""):
        self.sampling="default"
        self.thinking_tokens=None
        self.thinking_level=None
        self.thinking_seconds=0
        self.model = model
        self.characters=0
        self.remaining=0
        self.stop = threading.Event()
        self.sock = None
        self.rate = None
        self.partial = ""

    def cancel(self):
        self.stop.set()
        sock = self.sock
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def check(self):
        if self.stop.is_set():
            raise Stopped()

    def stream(self, messages, *, enable_thinking=False, limit=512, port=8080, emit=None,korean=False,effort=True):
        self.check()
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=180)
        context = messages
        enable_thinking=bool(self.thinking_tokens) if self.thinking_tokens is not None else enable_thinking
        # R1 distill templates open a thinking block even when the switch is off.
        if not enable_thinking and "deepseek-r1" in self.model.lower():
            context = [*messages,dict(role="assistant",content="<think>\n\n</think>\n\n")]
        args = dict(model="local",messages=context,stream=True,stream_options={"include_usage":True},
                    max_tokens=limit+(self.thinking_tokens or 0),
                    reasoning_budget_tokens=self.thinking_tokens if self.thinking_tokens is not None else limit//2 if enable_thinking else 0,
                    chat_template_kwargs={"enable_thinking":enable_thinking})
        if effort and self.thinking_level and self.thinking_tokens is not None:
            from reasoning_levels import EFFORTS
            args["reasoning_effort"]=EFFORTS[self.thinking_level] if self.thinking_tokens else "none"
        if korean:
            args["grammar"]=r"root ::= [^\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]*"
            args["temperature"]=0.35
            args["repeat_penalty"]=1.15
        args.update(SAMPLING.get(self.sampling,{}))
        timer=None
        expired=threading.Event()
        phase_lock=threading.Lock()
        answering=False
        def stop_thinking():
            with phase_lock:
                if answering:return
                expired.set()
                try:
                    if self.sock:self.sock.shutdown(socket.SHUT_RDWR)
                except OSError:pass
        try:
            conn.connect()
            self.sock = conn.sock
            self.check()
            conn.request("POST", "/v1/chat/completions", json.dumps(args), {"Content-Type":"application/json"})
            response = conn.getresponse()
            if response.status != 200:
                error = response.read(4096).decode(errors="replace")
                if response.status==400 and "reasoning_effort" in args and ("effort" in error.casefold() or "thinking" in error.casefold()):
                    conn.close()
                    return self.stream(messages,enable_thinking=enable_thinking,limit=limit,port=port,emit=emit,korean=korean,effort=False)
                if response.status == 400 and len(messages)>1 and messages[0]["role"]=="system":
                    if any(k in error.lower() for k in ("system role","system message","roles must alternate","only user","role system")):
                        merged = dict(messages[1], content=messages[0]["content"]+"\n\n"+messages[1]["content"])
                        return self.stream([merged,*messages[2:]],enable_thinking=enable_thinking,limit=limit,port=port,emit=emit,korean=korean,effort=effort)
                raise RuntimeError(error)
            started = time.monotonic()
            self.truncated=False
            sent = 0
            tokens = 0
            self.partial = ""
            raw=""
            self.rate = None
            for line in response:
                self.check()
                if not line.startswith(b"data:"):
                    continue
                data = line[5:].strip()
                if data == b"[DONE]":
                    break
                packet = json.loads(data)
                if packet.get("error"):
                    raise RuntimeError(str(packet["error"]))
                tokens = (packet.get("usage") or {}).get("completion_tokens",tokens)
                timings = packet.get("timings") or {}
                self.rate = timings.get("predicted_per_second") or self.rate
                if packet.get("choices"):
                    if packet["choices"][0].get("finish_reason")=="length":self.truncated=True
                    delta = packet["choices"][0].get("delta") or {}
                    raw+=delta.get("content") or ""
                    self.partial=visible_answer(raw,self.remaining)
                    if self.partial and not answering:
                        with phase_lock:answering=True
                        if timer:timer.cancel()
                    elif (not answering and timer is None and self.thinking_tokens is not None and self.thinking_seconds
                          and (delta.get("reasoning_content") or delta.get("reasoning")
                               or raw.lstrip().startswith("<think>") and "</think>" not in raw)):
                        timer=threading.Timer(self.thinking_seconds,stop_thinking)
                        timer.daemon=True
                        timer.start()
                    if self.remaining and len(self.partial)>=self.remaining:
                        self.partial=finish_reply(raw,self.remaining)
                        self.truncated=False
                        break
                    if emit and self.partial and time.monotonic()-sent > .09:
                        emit(self.partial)
                        sent = time.monotonic()
            else:
                raise ConnectionError(t("답변 연결이 끊겼습니다.", "Incomplete response stream."))
            self.check()
            if not self.rate and tokens:
                self.rate = tokens/max(.001, time.monotonic()-started)
            if not self.partial.strip() and not self.truncated:
                raise ValueError(t("빈 답변입니다. 추론을 끄거나 답변 길이를 늘려 보세요.", "Empty answer. Disable thinking or increase the length."))
            if expired.is_set():raise ThinkingTimedOut()
            return self.partial
        except (OSError,ValueError,http.client.HTTPException):
            self.check()
            if expired.is_set():raise ThinkingTimedOut() from None
            raise
        finally:
            if timer:
                with phase_lock:answering=True
                timer.cancel()
            self.sock = None
            conn.close()


def audit_rows(rows):
    seen = {}
    issues = []
    for i,row in enumerate(rows,1):
        key = " ".join(row["question"].casefold().split()).rstrip("?!？.")
        answer = row["answer"].strip()
        if not key or not answer:
            issues.append(((i-1,),f"#{i} · "+t("빈 항목","Empty field")))
        elif key in seen:
            previous, original = seen[key]
            kind = t("중복","Duplicate") if answer==original else t("답변 불일치","Conflicting answers")
            issues.append(((previous-1,i-1),f"#{previous} ↔ #{i} · {kind} · {key[:64]}"))
        else:
            seen[key] = (i,answer)
    return issues


def audit(rows):
    return [label for indices,label in audit_rows(rows)]

def korean_text(text):
    prose=re.sub(r"\x60{3}[\s\S]*?(?:\x60{3}|$)|\x60[^\x60]*\x60|https?://\S+","",text)
    if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f]",prose):
        return False
    if re.search(r"([가-힣][가-힣 ]{1,28}?)\1{3}",prose):
        return False
    for sentence in re.split(r"[\n.!?]",prose):
        words=re.findall("[A-Za-z]+",sentence)
        if any(word.lower() in {"the","you","is","am","are","was","this","please","it","that","and","will","for","with","your","they"} for word in words):
            return False
        if words and not re.search("[가-힣]",sentence) and any(word.islower() for word in words):
            return False
        if re.search(r"\b[a-z]+(?:\s+[a-z]+)+\b",sentence):
            return False
    return True


def complete(run,messages,*,limit,enable_thinking=False,emit=None,port=8080,korean=False):
    answer=""
    cap=getattr(run,"characters",0)
    if cap:
        messages=[dict(m) for m in messages]
        messages[0]["content"]+="\n"+length_rule(cap)
    prompt=messages
    for attempt in range(8 if cap else 3):
        run.check()
        run.remaining=cap-len(answer) if cap else 0
        def forward(chunk):
            emit(visible_answer(answer+chunk,cap))
        thinking=getattr(run,"thinking_tokens",None)
        if attempt and thinking is not None:run.thinking_tokens=None
        try:
            piece=run.stream(prompt,limit=limit,enable_thinking=enable_thinking and not attempt,
                             emit=forward if emit else None,port=port,korean=korean)
        except ThinkingTimedOut:
            continue
        finally:
            if thinking is not None:run.thinking_tokens=thinking
        if piece and answer.endswith(piece):break
        if answer and piece:
            for n in range(min(len(answer),len(piece),120),7,-1):
                if answer.endswith(piece[:n]):
                    piece=piece[n:]
                    break
        answer=visible_answer(answer+piece,cap)
        run.partial=answer
        if cap and len(answer)>=cap:return finish_reply(answer,cap)
        if not getattr(run,"truncated",False):return answer
        if not answer.strip():
            prompt=messages
            continue
        instruction="끊긴 부분부터 반복 없이 이어서 문장을 완성하세요." if korean else "Continue exactly from the cutoff in the same language, without repetition."
        prompt=[*messages[-1:],dict(role="assistant",content=answer[-1200:]),dict(role="user",content=instruction)]
        if messages[0]["role"]=="system":prompt.insert(0,messages[0])
    if not answer.strip():raise ValueError(t("답변 길이를 늘려 주세요.","Increase reply length."))
    if cap:return answer
    run.partial=answer+"\n\n"+t("〔길이 제한에 도달했습니다.〕","[Length limit reached.]")
    return run.partial

def english_text(text):
    prose=re.sub(r"`{3}[\s\S]*?(?:`{3}|$)|`[^`]*`|https?://\S+","",text)
    return not re.search(r"[가-힣ㄱ-ㅎㅏ-ㅣ぀-ヿ㐀-鿿豈-﫿]{2,}(?:\s+[가-힣ㄱ-ㅎㅏ-ㅣ぀-ヿ㐀-鿿]+|[。！？])",prose) and (
        re.search(r"[A-Za-z]",prose) is not None or re.search(r"[가-힣぀-ヿ㐀-鿿]",prose) is None)


def respond(run,messages,mode,*,limit,enable_thinking=False,emit=None,port=8080):
    if mode not in ("ko","en"):
        return complete(run,messages,limit=limit,enable_thinking=enable_thinking,emit=emit,port=port)
    context=[dict(m) for m in messages]
    korean=mode=="ko"
    rule=("한국어로만 자연스럽게 답하세요. 외국어 문장이나 한자는 섞지 마세요. 코드와 URL은 유지하세요."
          if korean else "Write all prose in English. Keep names, code and URLs as needed.")
    if context[0]["role"]=="system":context[0]["content"]+="\n"+rule
    else:context.insert(0,{"role":"system","content":rule})
    matches=korean_text if korean else english_text
    def validated(text):
        if emit and matches(text):emit(text)
    thinking=run.thinking_tokens
    for attempt in range(2):
        run.check()
        if attempt:run.thinking_tokens=0
        try:
            value=complete(run,context,limit=limit,enable_thinking=enable_thinking and attempt==0,
                             emit=validated if attempt==0 else None,port=port,korean=korean)
        finally:run.thinking_tokens=thinking
        if matches(value):return value
        run.partial=""
        context[-1]["content"]+="\n"+rule
    raise ValueError("한국어 답변을 만들지 못했습니다. 다시 생성하거나 다른 모델을 선택해 주세요." if korean else
                     "The model did not produce an English reply. Retry or choose another model.")

