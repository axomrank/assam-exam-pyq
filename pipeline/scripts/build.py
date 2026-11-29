"""Parse questions (repo extractor + generic parser), attach official keys, write work/out/*.json"""
import json,re,os,hashlib,collections,sys,glob
import pymupdf
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; W=B+'pipeline/work/'; P=[o for o in json.load(open(B+'pipeline/plan.json')) if 'code' in o]; KEYS=json.load(open(B+'pipeline/keys.json'))
sys.path.insert(0,B+'ocr-tools'); import ocr_scan as O
def textlines(o):
    src=B+o['src']; h=hashlib.sha256(open(src,'rb').read()).hexdigest()[:16]; d=pymupdf.open(src); out=[]
    for i in range(len(d)):
        c=f'{B}ocr-tools/cache/{h}/p{i+1:03d}.json'
        if os.path.exists(c): out.append((i+1,O.order(json.load(open(c)),False)))
        else: out.append((i+1,[x['t'] for x in pdflines(d[i])]))
    return out
def pdflines(p):
    L=[]
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            t=''.join(s['text'] for s in l['spans'])
            if t.strip(): L.append([l['bbox'][0],l['bbox'][1],l['bbox'][2],l['bbox'][3],t.strip(),1])
    return [{'t':x} for x in O.order({'lines':L,'w':p.rect.width},False)]
NUM=re.compile(r'^\W{0,2}(?:Q\.?\s*(?:No\.?)?\s*)?(\d{1,3})\s*[.):,\-]{0,2}(?:\s+|(?=[A-Z‘“"\'(]))(.*)$')
FOOT=re.compile(r'(?i)^(\W*p\.?\s?t\.?\s?o|\(?\s*\d{1,3}\s*\)?$|.*rough work|.*adda247|.*freshers ?now|\[?\s*contd|turn over|page[\s-]*\d*$|/?\d+\s*[-–]?\s*[A-D]?\s*(\[|$)|www\.|.*space for)')
OPTM=re.compile(r'(?:(?<=\s)|^)(?:[\(\[{]\s*([A-Da-d])\s*[\)\]}|]|([A-Da-d])\s*\)|([A-D])\s*\.(?=\s))\s*',re.M)
def split_opts(t):
    M=[(m.start(),m.end(),(m[1] or m[2] or m[3]).upper()) for m in OPTM.finditer(t)]
    for i,m in enumerate(M):
        if m[2]!='A': continue
        seq=[m]
        for n in M[i+1:]:
            if n[2]=='ABCD'[len(seq)]: seq.append(n)
            if len(seq)==4: break
        if len(seq)==4:
            e=[x[0] for x in seq[1:]]+[len(t)]; op={x[2]:re.sub(r'\s+',' ',t[x[1]:y]).strip() for x,y in zip(seq,e)}
            return t[:m[0]].strip(),op
    return t.strip(),{}
def generic(o):
    blocks=[];cur=None;last=0
    for pg,L in textlines(o):
        for l in L:
            l=l.strip(); m=NUM.match(l)
            if m and (last<int(m[1])<=last+3 or (int(m[1])==1 and (last<14) )) and len(m[2])>2:
                n=int(m[1])
                if n==1: blocks=[]
                cur=[n,pg,[m[2]]]; blocks.append(cur); last=n; continue
            if cur is not None and not FOOT.match(l): cur[2].append(l)
    out={}
    for n,pg,t in blocks:
        q,op=split_opts('\n'.join(t))
        if len(op)==4 and all(op.values()) and all(len(v)<260 for v in op.values()) and 6<len(q)<2500: out[n]=dict(q_no=n,question=q,options=op,page=pg,parser='generic')
    return out
def tetkey(p):
    S=collections.defaultdict(set)
    for pg in pymupdf.open(p):
        t=pg.get_text('words'); txt=pg.get_text()
        m=re.search(r'Booklet Code\s*[-–:]\s*([A-F])',txt)
        if not m or m[1]!='A': continue
        rows=collections.defaultdict(list)
        for w in t: rows[round(w[1]/4)].append(w)
        for r in rows.values():
            r=[w[4] for w in sorted(r)]
            for a,b in zip(r,r[1:]):
                if re.fullmatch(r'\d{1,3}',a) and re.fullmatch(r'[A-D]{1,4}',b): S[int(a)].add(b)
    return {k:','.join(next(iter(v))) for k,v in S.items() if len(v)==1}
R=[];os.makedirs(W+'out',exist_ok=True)
for o in P:
    k=f"{o['exam']}/{o['cycle']}/{o['code']}"; f=f"{W}exams/{o['exam']}/{o['cycle']}/data/{o['code']}.json"
    E={q['q_no']:q for q in (json.load(open(f)) if os.path.exists(f) else [])}
    good=lambda q:len(q['options'])==4 and all(q['options'].values()) and len(q.get('question') or '')>5
    try: G=generic(o) if o['exam'] not in('TET','HS-TET','TET-cum-Recruitment') or o['scan'] else {}
    except Exception as e: G={}; print('ERR',k,e)
    Q={}
    for n in sorted(set(E)|set(G)):
        e=E.get(n);g=G.get(n)
        if e and (good(e) or not g): Q[n]=dict(e,parser='extractor')
        elif g: Q[n]=g
    key=KEYS.get(k,{}); ser=o.get('series'); ans={}
    if o['exam']=='TET' and o['cycle']=='2026': ans=tetkey(f"{B}downloads/TET/2026/source/answer_keys/{o['code']}_final_key.pdf"); ksrc='official_final_key'; ser='A'
    else:
        S=key.get('series',{}); ans={int(a):b for a,b in S.get(ser,{}).items()} if ser in S else {}; ksrc='official_final_key' if any(re.search(r'(?i)final|FAns',x) for x in key.get('files',[])) else 'official_provisional_key'
    for n,q in Q.items(): q['answer']=ans.get(n); q['answer_source']=ksrc if ans.get(n) else None
    mx=max(Q) if Q else 0; ok=sum(good(q) for q in Q.values())
    json.dump(list(Q.values()),open(W+'out/'+k.replace('/','__')+'.json','w'),ensure_ascii=False)
    R.append(dict(key=k,n=len(Q),max=mx,good=ok,ans=sum(bool(q['answer']) for q in Q.values()),ser=ser,keyser={a:len(b) for a,b in key.get('series',{}).items()}))
json.dump(R,open(W+'build.json','w')); print('papers',len(R),'questions',sum(r['n'] for r in R),'good',sum(r['good'] for r in R),'answered',sum(r['ans'] for r in R))
if len(sys.argv)>1:
    for r in sorted(R,key=lambda r:r['good']): print(r['good'],r['n'],r['max'],r['ans'],r['ser'],r['key'][-60:])
