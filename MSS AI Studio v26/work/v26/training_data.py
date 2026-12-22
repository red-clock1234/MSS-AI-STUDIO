from language import tr, preferences
"""Import question/answer records without changing existing data on validation errors."""
import csv
import json
from pathlib import Path

def read_training_file(filename):
    p=Path(filename)
    text=p.read_text(encoding="utf-8-sig")
    if p.suffix.lower()==".csv":
        import io
        records=list(csv.DictReader(io.StringIO(text)))
    elif p.suffix.lower()==".jsonl":
        records=[json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        records=json.loads(text)
        if isinstance(records,dict):records=[records]
    if not isinstance(records,list) or not records:raise ValueError(tr("질문·답변 데이터가 없습니다."))
    result=[]
    for index,row in enumerate(records,1):
        if not isinstance(row,dict):raise ValueError(f"{index}{tr('번째 항목은 객체여야 합니다.')}")
        q=row.get("question",row.get("질문"));a=row.get("answer",row.get("답변"))
        if not isinstance(q,str) or not isinstance(a,str) or not q.strip() or not a.strip():
            raise ValueError(f"{index}{tr('번째 항목에 비어 있지 않은 question/answer (또는 질문/답변)가 필요합니다.')}")
        result.append({"question":q.strip(),"answer":a.strip()})
    return result
