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
    if path.stat().st_size > 40 * 1024**2:
        raise ValueError(t("파일당 최대 40MB입니다.", "Maximum file size is 40 MB."))
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        wheel = str(Path(__file__).with_name("pypdf.whl"))
        if wheel not in sys.path:
            sys.path.insert(0, wheel)
        from pypdf import PdfReader
        reader = PdfReader(path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif suffix == ".docx":
        with zipfile.ZipFile(path) as archive:
            if archive.getinfo("word/document.xml").file_size > 30 * 1024**2:
                raise ValueError("DOCX XML > 30 MB")
            root = ET.fromstring(archive.read("word/document.xml"))
        text = "\n".join("".join(node.text or "" for node in p.findall(".//{*}t"))
                         for p in root.findall(".//{*}p"))
    elif suffix in {".txt", ".md", ".csv", ".json", ".jsonl"}:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            text = path.read_text(encoding="cp949")
    else:
        raise ValueError("PDF, DOCX, TXT, MD, JSON, JSONL, CSV")
    text = text.strip().replace("\x00", "")
    if not text:
        raise ValueError(t("읽을 수 있는 텍스트가 없습니다.", "No extractable text."))
    if len(text) > 2_000_000:
        raise ValueError(t("문서를 200만 자 이하로 나눠 주세요.", "Split into documents of up to 2M characters."))
    return text


def terms(text):
    for word in re.findall(r"\w+", text.casefold()):
        yield word
        if re.search("[가-힣]", word):
            for i in range(len(word)-1):
                yield word[i:i+2]


def snippets(docs, query):
    from search_index import matches
    words = set(terms(query))
    candidates = []
    counts = Counter()
    for name, text in docs.items():
        for start,common in matches(text,words):
            block = text[start:start+540]
            counts.update(common)
            candidates.append((name, start, block, common))
    def score(item):
        return sum(math.log((len(candidates)+1)/counts[key]) for key in item[3])
    hits = [row for row in sorted(candidates, key=score, reverse=True) if row[3]]
    if not hits and candidates:
        hits = candidates[:1]
    return [(f"{name} · {start+1}–{start+len(block)}", block) for name,start,block,_ in hits[:2]]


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
    return min(1536,max(256,run.characters*2)+(768 if reasoning else 0))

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

class Generation:
    def __init__(self,model=""):
        self.sampling="default"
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

    def stream(self, messages, *, enable_thinking=False, limit=512, port=8080, emit=None,korean=False):
        self.check()
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=180)
        context = messages
        # R1 distill templates open a thinking block even when the switch is off.
        if not enable_thinking and "deepseek-r1" in self.model.lower():
            context = [*messages,dict(role="assistant",content="<think>\n\n</think>\n\n")]
        args = dict(model="local",messages=context,stream=True,stream_options={"include_usage":True},
                    max_tokens=limit,reasoning_budget=limit//2 if enable_thinking else 0,
                    chat_template_kwargs={"enable_thinking":enable_thinking})
        if korean:
            args["grammar"]=r"root ::= [^\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]*"
            args["temperature"]=0.35
            args["repeat_penalty"]=1.15
        args.update(SAMPLING.get(self.sampling,{}))
        try:
            conn.connect()
            self.sock = conn.sock
            self.check()
            conn.request("POST", "/v1/chat/completions", json.dumps(args), {"Content-Type":"application/json"})
            response = conn.getresponse()
            if response.status != 200:
                error = response.read(4096).decode(errors="replace")
                if response.status == 400 and len(messages)>1 and messages[0]["role"]=="system":
                    if any(k in error.lower() for k in ("system role","system message","roles must alternate","only user","role system")):
                        merged = dict(messages[1], content=messages[0]["content"]+"\n\n"+messages[1]["content"])
                        return self.stream([merged,*messages[2:]],enable_thinking=enable_thinking,limit=limit,port=port,emit=emit,korean=korean)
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
                    if self.remaining and len(self.partial)>=self.remaining:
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
            return self.partial
        finally:
            self.sock = None
            conn.close()


def audit(rows):
    seen = {}
    issues = []
    for i,row in enumerate(rows,1):
        key = " ".join(row["question"].casefold().split()).rstrip("?!？.")
        answer = row["answer"].strip()
        if not key or not answer:
            issues.append(f"#{i} · "+t("빈 항목","Empty field"))
        elif key in seen:
            previous, original = seen[key]
            kind = t("중복","Duplicate") if answer==original else t("답변 불일치","Conflicting answers")
            issues.append(f"#{previous} ↔ #{i} · {kind} · {key[:64]}")
        else:
            seen[key] = (i,answer)
    return issues


def generate_pairs(docs, run, *, limit=6, progress=None):
    blocks = [text[i:i+1100] for text in docs.values() for i in range(0,len(text),1100)]
    pairs = []
    if limit:
        blocks=blocks[:limit]
    if progress:
        progress(0,len(blocks))
    for number,block in enumerate(blocks,1):
        run.check()
        prompt = t("자료에서 질문 하나와 정확한 답 하나를 한국어로 만드세요.", "Create one factual question and answer in English from this passage.")
        output = run.stream([dict(role="user",content=prompt+' Return JSON only: {"question":"...", "answer":"..."}\n'+block)],limit=384)
        if progress:
            progress(number,len(blocks))
        for match in re.finditer(r"\{[^{}]+\}",output):
            try:
                item = json.loads(match[0])
            except ValueError:
                continue
            if all(isinstance(item.get(k),str) and item[k].strip() for k in ("question","answer")):
                pair={k:item[k].strip() for k in ("question","answer")}
                if pair not in pairs and all(v!="..." for v in pair.values()):
                    pairs.append(pair)
    if not pairs:
        raise ValueError(t("모델이 유효한 질문·답변을 생성하지 못했습니다.", "No valid pairs returned by model."))
    return pairs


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
        messages[0]["content"]+=f"\nKeep the final reply within {cap} characters, including spaces. Finish the thought concisely."
    prompt=messages
    for attempt in range(8 if cap else 3):
        run.check()
        run.remaining=cap-len(answer) if cap else 0
        def forward(chunk):
            emit(visible_answer(answer+chunk,cap))
        piece=run.stream(prompt,limit=limit,enable_thinking=enable_thinking and not attempt,
                         emit=forward if emit else None,port=port,korean=korean)
        if piece and answer.endswith(piece):break
        if answer and piece:
            for n in range(min(len(answer),len(piece),120),7,-1):
                if answer.endswith(piece[:n]):
                    piece=piece[n:]
                    break
        answer=visible_answer(answer+piece,cap)
        run.partial=answer
        if cap and len(answer)>=cap:return answer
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

def respond(run,messages,mode,*,limit,enable_thinking=False,emit=None,port=8080):
    if mode!="ko":
        return complete(run,messages,limit=limit,enable_thinking=enable_thinking,emit=emit,port=port)
    context=[dict(m) for m in messages]
    rule="한국어로만 자연스럽게 답하세요. 외국어 문장이나 한자를 섞지 마세요. 모르는 사실은 추측하지 마세요."
    context[0]["content"]+="\n"+rule
    def validated(text):
        if emit and korean_text(text):
            emit(text)
    for attempt in range(2):
        run.check()
        value=complete(run,context,limit=limit,enable_thinking=enable_thinking and attempt==0,
                         emit=validated if attempt==0 else None,port=port,korean=True)
        if korean_text(value):
            return value
        run.partial=""
        context[-1]["content"]+="\n위 질문에 한글로만 짧고 정확하게 답하세요. 영어 예시와 번역문은 생략하세요."
    raise ValueError("한국어 답변을 만들지 못했습니다. 다른 모델을 선택하거나 다시 생성해 주세요.")

