"""Local BM25 search for attached documents and table rows."""
from collections import Counter
from functools import lru_cache
import math
import re
import unicodedata

STOP_WORDS = set("""
the a an and is are for of to in that it with on my who what when how where tell me please
어떤 무엇 뭐야 언제 어디 누가 얼마나 몇 알려줘 알려주세요 확인 보여줘 문서 파일 주세요 관련 내용 건가요
""".split())
WORD = re.compile(r"[^\W_]+(?:[-./][^\W_]+)*")
PARTICLE = re.compile(r"(?<=[가-힣]{2})(?:으로|에서|에게|까지|부터|은|는|이|가|을|를|의|도|에|만)$")
KOREAN = re.compile(r"[가-힣]+")

def normalized(text):
    return unicodedata.normalize("NFKC", text).casefold()

@lru_cache(maxsize=2048)
def features(text):
    counts = Counter()
    for word in WORD.findall(normalized(text)):
        if word in STOP_WORDS:
            continue
        stem = PARTICLE.sub("", word)
        counts["w:"+stem] += 1
        for part in KOREAN.findall(stem):
            counts.update("g:"+part[i:i+2] for i in range(len(part)-1))
        if "-" in stem or "/" in stem or "." in stem:
            counts.update("w:"+part for part in re.split(r"[-/.]", stem) if len(part)>1)
    return counts

def bm25(key, count, length, average, frequency, total):
    idf = math.log1p((total-frequency[key]+0.5)/(frequency[key]+0.5))
    saturation = count*2.2/(count+1.2*(0.25+0.75*length/average))
    return idf*saturation*(0.3 if key.startswith("g:") else 1.0)

def label_for(chunk):
    return " · ".join(str(x) for x in (chunk["source"], chunk.get("location"), "#"+str(chunk["part"])) if x)

def units(docs):
    from doc_reader import select
    for chunk in select(docs):
        label = label_for(chunk)
        rows = chunk.get("rows")
        cols = chunk.get("columns")
        if chunk["type"]=="table" and isinstance(rows,list) and isinstance(cols,list) and cols and rows:
            for offset,row in enumerate(rows):
                values = " | ".join(f"{col}: {cell}" for col,cell in zip(cols,row) if cell)
                yield label, values, int(chunk.get("start",1))+offset
        elif chunk["text"].strip():
            yield label,chunk["text"],None

def excerpt(body, query_terms, limit):
    if len(body)<=limit:
        return body
    windows = [body[start:start+limit] for start in range(0,len(body),max(1,limit-220))]
    best = max(range(len(windows)),key=lambda i:sum(1 if k.startswith("w:") else .15
                                                      for k in query_terms.keys() & features(windows[i]).keys()))
    return ("… " if best else "")+windows[best].strip()

def search(docs, query, max_chars=2450):
    tokens = features(query.strip()[:1600])
    if not docs or not tokens:
        return []
    indexed = [(label,body,row,features(body)) for label,body,row in units(docs)]
    if not indexed:
        return []
    sizes = [sum(item[-1].values()) for item in indexed]
    average = max(1,sum(sizes)/len(sizes))
    frequency = Counter(key for _,_,_,counts in indexed for key in counts if key in tokens)
    phrases = re.findall(r'"([^"\n]+)"|“([^”\n]+)”',normalized(query[:1600]))
    exact = [left or right for left,right in phrases]
    best, ranked = {}, []
    for (label,body,row,counts), size in zip(indexed,sizes):
        shared = tokens.keys() & counts.keys()
        whole = sum(key.startswith("w:") for key in shared)
        # Two distinct bigrams or a full term keep noun+particle and compound matches.
        if not whole and len(shared)<2:
            continue
        score = sum(bm25(key,counts[key],size,average,frequency,len(indexed)) for key in shared)
        score += whole*.35 + 3*sum(value in normalized(body) for value in exact)
        ranked.append((score,label,body,row))
    ranked.sort(key=lambda item:-item[0])
    seen, items = set(), []
    for score,label,body,row in ranked:
        identity = (label,row) if row is not None else re.sub(r"\s+"," ",normalized(body)).strip()
        if identity in seen or best.get(label,0)>=2:
            continue
        if items and score < ranked[0][0]*.19:
            break
        title=label if row is None else label+f" · row {row}"
        content=excerpt(body,tokens,990)
        if len(content)>max_chars:
            continue
        seen.add(identity)
        best[label]=best.get(label,0)+1
        items.append((title,content))
        max_chars-=len(content)+len(title)
        if len(items)>=4 or max_chars<240:
            break
    return items

