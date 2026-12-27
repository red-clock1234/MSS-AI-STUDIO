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
        for question,answer in unpack(row,index):
            if not all(isinstance(value,str) and value.strip() for value in (question,answer)):
                raise ValueError(f"#{index} · "+tr("질문·답변 데이터가 없습니다."))
            result.append({"question":question.strip(),"answer":answer.strip()})
    return result


def unpack(row,index):
    """Convert supervised examples to the question/answer pairs used by Studio."""
    if "messages" in row or "conversations" in row:
        turns=row.get("messages",row.get("conversations"))
        if not isinstance(turns,list) or not turns:
            raise ValueError(f"#{index} · messages")
        context=[]
        question=None
        for number,turn in enumerate(turns,1):
            if not isinstance(turn,dict):
                raise ValueError(f"#{index} · messages[{number}]")
            role=turn.get("role",turn.get("from"))
            text=turn.get("content",turn.get("value"))
            if not isinstance(text,str) or not text.strip():
                raise ValueError(f"#{index} · messages[{number}]")
            if role=="system" and number==1:
                context.append(text)
            elif role in ("user","human") and question is None:
                question=text
            elif role in ("assistant","gpt") and question is not None:
                yield "\n".join([*context,question]),text
                context.extend(["User: "+question,"Assistant: "+text])
                question=None
            else:
                raise ValueError(f"#{index} · messages[{number}] · user → assistant")
        if question is not None or len(context)<2:
            raise ValueError(f"#{index} · user → assistant")
    elif "instruction" in row:
        prompt=row["instruction"]
        extra=row.get("input") or ""
        if not isinstance(prompt,str) or not isinstance(extra,str):
            raise ValueError(f"#{index} · instruction / input")
        yield prompt+"\n"+extra,row.get("output")
    else:
        yield row.get("question",row.get("질문",row.get("prompt"))),row.get("answer",row.get("답변",row.get("completion")))
