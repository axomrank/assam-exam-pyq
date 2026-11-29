import re,json,subprocess
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; W=B+'pipeline/work/out/'
import importlib.util,sys
src=open(B+'pipeline/build.py').read(); ns={}; exec(src[src.index('NUM=re'):src.index('def generic')],{'re':re},ns); 
g={'re':re,**ns}; exec(src[src.index('NUM=re'):src.index('def generic')],g); split=g['split_opts']
t=subprocess.run(['pdftotext','-layout',B+'downloads/TET/2023/source/Assam-TET-2023-Question-Paper-I-SET-A.pdf','-'],capture_output=True).stdout.decode('utf8','replace')
Q={};cur=None
for l in t.split('\n'):
    m=re.match(r'^\s*(\d{1,3})\.\s+(\S.*)',l)
    bad=bool(re.search(r'[`~{}|\\^]|[^\x00-\x7f–—‘’“”°×÷²³½¼¾₹π√]',l))
    if m:
        n=int(m[1]); cur=None
        if 1<=n<=150 and not bad and re.search(r'[A-Za-z]{2}',m[2]): cur=Q.setdefault(n,[]); cur.append(m[2])
    elif cur is not None and l.strip():
        if re.match(r'^\s*(LPT|UPT|\d+\s*$|P\.T\.O|\[)|.*/P-I/',l): continue
        if bad: cur=None
        else: cur.append(l.strip())
out=[]
for n in sorted(Q):
    q,o=split('\n'.join(Q[n]))
    if len(o)==4 and all(o.values()) and len(q)>8: out.append(dict(q_no=n,question=q,options=o,page=None,answer=None,answer_source=None,images=[],has_visual=False))
json.dump(out,open(W+'TET__2023__Paper-I.json','w'),ensure_ascii=False); print('TET 2023 P-I',len(out),[x['q_no'] for x in out][-3:]); print([ (x['question'][:60],list(x['options'].values())[0][:20]) for x in out[10:13]])
t=re.sub(r'<!-- page \d+ -->','',open(B+'text/Assam-Police-SI/2020/source/SI-2020-11-22_memory-based.pdf.md').read()); out=[]
for b in re.split(r'(?=Que\.?\s*\d+)',t)[1:]:
    n=int(re.match(r'Que\.?\s*(\d+)',b)[1]); a=re.search(r'Correct Option\s*-\s*(\d)',b); body=re.sub(r'^Que\.?\s*\d+\s*','',b[:a.start()] if a else b)
    L=[x.strip() for x in body.split('\n') if x.strip() and not re.search(r'(?i)adda|lh2|google|get it on|play$|personal|attempt|mock|www',x)]
    op={};q=[]
    for x in L:
        m=re.match(r'^([1-4])\s*[.)]\s*(.+)',x)
        if m and int(m[1])==len(op)+1: op['ABCD'[len(op)]]=m[2]
        elif op: op[list(op)[-1]]+=' '+x
        else: q.append(x)
    if len(op)==4 and q: out.append(dict(q_no=n,question='\n'.join(q),options=op,page=None,answer='ABCD'[int(a[1])-1] if a and a[1] in '1234' else None,answer_source='third_party_memory_based',images=[],has_visual=False))
seen={};[seen.setdefault(x['q_no'],x) for x in out]; out=list(seen.values())
json.dump(out,open(W+'Assam-Police-SI__2020__SI-2020-11-22-memory-based.json','w'),ensure_ascii=False); print('SI 2020',len(out)); print([(x['question'][:50],x['options'][x['answer']][:25]) for x in out[5:9] if x['answer']])
