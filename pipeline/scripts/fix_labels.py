"""Fill option labels that OCR dropped, only when the rest of the question proves them.
Filled labels are written [B?]. Raw OCR stays in cache/."""
import json,re
QN=re.compile(r'^\s*(?:Q\.?\s*)?\d{1,3}\s*[.)]\s*\S')
KN=re.compile(r'^[\(\[{]\s*([A-Da-d])\s*[\)\]}|]\s*|^([A-D])\)\s*')
BR=re.compile(r'^[\(\[{]\)?\s*(?![ivxIVX]{1,4}[\)\]]|[0-9]{1,2}[\)\]]|[A-Za-z][\)\]])(?=[A-Za-z0-9])')
def fix(t):
    st=dict(known=0,broken=0,filled=0)
    pages=re.split(r'(?m)^(<!-- page \d+ -->)$',t)
    for pi in range(len(pages)):
        L=pages[pi].split('\n'); segs=[];cur=None
        for i,l in enumerate(L):
            if QN.match(l): cur=[];segs.append(cur)
            if cur is None: continue
            for m in re.finditer(r'\S(?:.*?\S)?(?=\s{2,}|$)',l):
                k=KN.match(m[0]); b=None if k else BR.match(m[0])
                if k: cur.append([i,m.start(),(k[1] or k[2]).upper(),0])
                elif b: cur.append([i,m.start(),None,b.end()])
        ed={}
        for s in segs:
            st['known']+=sum(x[2] is not None for x in s); st['broken']+=sum(x[2] is None for x in s)
            # two leading statements such as "(Note" would break the count, so only exact groups of four qualify
            if len(s)!=4 or not any(x[2] is None for x in s) or sum(x[2] is not None for x in s)<1: continue
            rows=[x[0] for x in s]; two=rows[0]==rows[1]!=rows[2]==rows[3]
            ok=[o for o in (['ABCD','ACBD'] if two else ['ABCD']) if all(x[2] in(None,o[j]) for j,x in enumerate(s))]
            if len(ok)!=1: continue
            for j,x in enumerate(s):
                if x[2] is None: ed.setdefault(x[0],[]).append((x[1],x[3],ok[0][j])); st['filled']+=1
        for i,e in ed.items():
            for p,n,c in sorted(e,reverse=True): L[i]=L[i][:p]+f'[{c}?] '+L[i][p+n:]
        pages[pi]='\n'.join(L)
    return ''.join(pages),st
if __name__=='__main__':
    I=json.load(open('list_ocr_index.json')); T=dict(known=0,broken=0,filled=0)
    for r in I:
        if 'answer_keys' in r['path']: continue
        f='../text/'+r['path']+'.md'; t=open(f).read()
        if re.search(r'\[[A-D]\?\]',t): continue
        n,s=fix(t); r['labels_inferred']=s['filled']; r['labels_unresolved']=s['broken']-s['filled']
        assert len(re.findall(r'[A-Za-z]{3,}',n))==len(re.findall(r'[A-Za-z]{3,}',t)),f
        open(f,'w').write(n)
        for k in T: T[k]+=s[k]
    json.dump(I,open('list_ocr_index.json','w')); print(T)
