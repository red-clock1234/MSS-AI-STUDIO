"""Shared extraction for reference documents and training. No model calls here."""
import csv, hashlib, io, os, re, sys, tempfile, unicodedata, zipfile, threading
from collections import Counter
from pathlib import Path
from knowledge import t

_load_lock=threading.Lock()

def libraries():
    with _load_lock:_load_libraries()

def _load_libraries():
    root=Path(__file__).resolve().parent
    packages=sorted((root/'doc_wheels').glob('*.whl'))
    if sys.implementation.cache_tag!='cpython-313' or sys.maxsize<2**32:
        return  # use site packages on other Python builds
    key=hashlib.sha256(str([(p.name,p.stat().st_size) for p in packages]).encode()).hexdigest()[:16]
    dest=root/'doc_cache'/key
    if not dest.exists():
        dest.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent,ignore_cleanup_errors=True) as tmp:
            for wheel in packages:
                with zipfile.ZipFile(wheel) as z:z.extractall(tmp)
            try:os.rename(tmp,dest)
            except FileExistsError:pass
    if str(dest) not in sys.path:sys.path.insert(0,str(dest))

def clean(value):
    text=unicodedata.normalize('NFKC',str(value if value is not None else ''))
    text=re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\ufeff]','',text)
    return '\n'.join(re.sub(r'[^\S\n]+',' ',s).strip() for s in text.splitlines() if s.strip())

def passages(text):
    block=''
    for line in clean(text).splitlines():
        if re.match(r'^(?:#{1,6}\s|제\s*\d+\s*[편장절조항]|(?:\d+[.)]|\d+(?:\.\d+)+)\s|(?:chapter|article|section)\s+\d+)',line,re.I):
            if block:yield block
            block=''
        if len(block)+1+len(line)>1500 and block:
            yield block
            block=''
        while len(line)>1500:
            pos=max(line.rfind('. ',0,1500),line.rfind(' ',0,1500))+1 or 1500
            yield line[:pos].strip()
            line=line[pos:].lstrip()
        block=(block+'\n'+line).strip()
    if block:yield block

def tables(rows,label):
    rows=[[clean(c).replace('\n',' ') for c in r] for r in rows]
    rows=[r for r in rows if any(r)]
    if not rows:return
    if len(rows)==1:
        yield from prose(' | '.join(rows[0]),label)
        return
    n=max(map(len,rows))
    header=rows[0]+['']*(n-len(rows[0]))
    cols=[]
    for i,key in enumerate(header,1):
        val=key or f'Column {i}'
        while val in cols:val+=f' ({i})'
        cols.append(val)
    body=[r+['']*(n-len(r)) for r in rows[1:] if r!=header]
    for start in range(0,len(body),30):
        batch=body[start:start+30]
        yield dict(type='table',location=label,columns=cols,rows=batch,start=start+1,
                   text='\n'.join(' | '.join(r) for r in [cols]+batch))

def prose(text,label=''):
    for block in passages(text):yield dict(type='text',location=label,text=block)

def pdf_rows(table):
    values=table.extract()
    # Fill only rectangles physically covered by a spanning cell.
    xs=sorted({c[0] for c in table.cells})
    ys=sorted({c[1] for c in table.cells})
    result=[['']*len(xs) for _ in ys]
    for row,vals in zip(table.rows,values):
        for cell,value in zip(row.cells,vals):
            if cell is None:continue
            x,y,x2,y2=cell
            for j,yy in enumerate(ys):
                if y<=yy<y2:
                    for i,xx in enumerate(xs):
                        if x<=xx<x2:result[j][i]=value
    return result

def pdf(path):
    import pdfplumber
    pages=[]
    with pdfplumber.open(path) as book:
        for page in book.pages:
            grids=page.find_tables()
            rects=[g.bbox for g in grids]
            def outside(c):
                x=(c['x0']+c['x1'])/2
                y=(c['top']+c['bottom'])/2
                return not any(a<=x<=b and u<=y<=v for a,u,b,v in rects)
            lines=clean(page.filter(outside).extract_text() or '').splitlines()
            pages.append((lines,[pdf_rows(g) for g in grids]))
            page.close()
    def signature(line):return re.sub(r'\b\d+\s*/\s*\d+$','#',line)
    heads=Counter(signature(lines[0]) for lines,_ in pages if lines)
    for i,(lines,grids) in enumerate(pages,1):
        if len(lines)>1 and heads[signature(lines[0])]>=max(2,len(pages)*.5):lines=lines[1:]
        yield from prose('\n'.join(lines),f'p.{i}')
        for j,rows in enumerate(grids,1):yield from tables(rows,f'p.{i} T{j}')

def extract(path):
    kind=path.suffix.lower()
    if kind in ('.txt','.md','.json','.jsonl','.csv'):
        try:text=path.read_text(encoding='utf-8-sig')
        except UnicodeDecodeError:text=path.read_text(encoding='cp949')
        if kind=='.csv':yield from tables(csv.reader(io.StringIO(text)),'T1')
        else:
            pages=[clean(page).splitlines() for page in text.split('\f')]
            heads=Counter(lines[0] for lines in pages if lines)
            for i,lines in enumerate(pages,1):
                if len(lines)>1 and heads[lines[0]]>=max(2,len(pages)*.5):lines=lines[1:]
                yield from prose('\n'.join(lines),f'p.{i}' if len(pages)>1 else '')
        return
    libraries()
    if kind=='.pdf':
        yield from pdf(path)
        return
    if kind not in ('.xlsx','.docx'):raise ValueError('PDF, DOCX, XLSX, TXT, MD, JSON, JSONL, CSV')
    with zipfile.ZipFile(path) as z:
        if sum(f.file_size for f in z.infolist())>100_000_000:raise ValueError('Uncompressed XML > 100 MB')
    if kind=='.docx':
        import docx
        from docx.table import Table
        lines=[]
        idx=0
        for part in docx.Document(path).iter_inner_content():
            if isinstance(part,Table):
                yield from prose('\n'.join(lines))
                lines=[]
                idx+=1
                yield from tables([[cell.text for cell in row.cells] for row in part.rows],f'T{idx}')
            else:
                if part.style and part.style.name.startswith('Heading'):lines.append('# '+part.text)
                else:lines.append(part.text)
        yield from prose('\n'.join(lines))
    else:
        import openpyxl
        book=openpyxl.load_workbook(path,data_only=True,keep_links=False)
        try:
            for sheet in book:
                if sheet.max_row*sheet.max_column>1_000_000:raise ValueError('Sheet > 1M cells')
                data=[list(r) for r in sheet.values]
                for area in sheet.merged_cells.ranges:
                    val=data[area.min_row-1][area.min_col-1]
                    for r,c in area.cells:data[r-1][c-1]=val
                yield from tables(data,sheet.title)
        finally:book.close()

def tag(name,items):
    prefix=hashlib.sha256(name.encode()).hexdigest()[:12]
    for i,item in enumerate(items,1):
        yield dict(item,id=f'{prefix}-{i}',source=name,part=i)

def read(path):
    if path.stat().st_size>40*1024**2:raise ValueError('Maximum 40 MB')
    try:chunks=list(tag(path.name,extract(path)))
    except ModuleNotFoundError as e:
        raise ValueError(t("Python 3.13 x64에서 실행하거나 문서 패키지를 설치하세요.","Use Python 3.13 x64 or install document libraries.")+str(e)) from e
    if not chunks:raise ValueError(t("읽을 글이나 표가 없습니다. 스캔한 PDF는 문자 인식 후 추가하세요.","No text or tables. Run OCR on scanned PDFs first."))
    if sum(len(c['text']) for c in chunks)>2_000_000:raise ValueError(t('문서를 200만 자 이하로 나눠 주세요.','Split into documents of up to 2M characters.'))
    return chunks

def select(docs,limit=None):
    out=[]
    for name,data in docs.items():
        chunks=tag(name,prose(data)) if isinstance(data,str) else data
        for chunk in chunks:
            out.append(chunk)
            if limit and len(out)>=limit:return out
    return out

