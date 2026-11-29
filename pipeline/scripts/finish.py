import json,re,os,csv,hashlib,shutil,collections
from concurrent.futures import ProcessPoolExecutor
import ocr_scan as O, fix_labels as F
D='../downloads';T='../text'
def hi(a):
    src,i,cf=a; import pymupdf,numpy as np
    o=json.load(open(cf)); old=sum(l[5] for l in o['lines'])/max(1,len(o['lines']))
    p=pymupdf.open(src)[i]; z=3600/max(p.rect.width,p.rect.height); px=p.get_pixmap(matrix=pymupdf.Matrix(z,z),colorspace=pymupdf.csRGB,alpha=False)
    img=np.frombuffer(px.samples,dtype=np.uint8).reshape(px.height,px.width,3)[:,:,::-1].copy(); r=O.engine()(img)
    L=[[min(float(q[0]) for q in b),min(float(q[1]) for q in b),max(float(q[0]) for q in b),max(float(q[1]) for q in b),t,round(float(s),3)] for b,t,s in zip(r.boxes if r.boxes is not None else [],r.txts or [],r.scores or [])]
    new=sum(l[5] for l in L)/max(1,len(L)); e=lambda X:len(re.findall(r'\b(the|of|is|in|and|to|which|following)\b',' '.join(l[4] for l in X),re.I))
    if new>old+.01 and e(L)>=e(o['lines']): json.dump({'w':px.width,'h':px.height,'lines':L},open(cf,'w'),ensure_ascii=False); return src,1
    return src,0
if __name__=='__main__':
    I=json.load(open('list_ocr_index.json')); jobs=[]
    H={r['path']:hashlib.sha256(open(f"{D}/{r['path']}",'rb').read()).hexdigest()[:16] for r in I}
    for r in I:
        if r['path'].startswith('_') or not r['low_pages']: continue
        for i in range(r['pages']):
            cf=f"cache/{H[r['path']]}/p{i+1:03d}.json"; o=json.load(open(cf)); s=[l[5] for l in o['lines']]
            if s and sum(s)/len(s)<.85 and len(re.findall(r'\b(the|of|is|in|and|to|which|following)\b',' '.join(l[4] for l in o['lines']),re.I))>=6: jobs.append((f"{D}/{r['path']}",i,cf))
    with ProcessPoolExecutor(6) as ex: res=list(ex.map(hi,jobs))
    print('re-read',len(jobs),'improved',sum(x[1] for x in res))
    tot=collections.Counter()
    for r in I:   # rebuild every scan's markdown from cache, then repair labels
        key='answer_keys' in r['path']; md=[];sc=[];low=0
        for i in range(r['pages']):
            o=json.load(open(f"cache/{H[r['path']]}/p{i+1:03d}.json")); s=[l[5] for l in o['lines']]; sc+=s; low+=bool(not s or sum(s)/len(s)<.85)
            md.append(f'<!-- page {i+1} -->\n\n'+'\n'.join(O.order(o,key)))
        t='\n\n'.join(md)+'\n'; n=0;u=0
        if not key:
            t2,st=F.fix(t); t2,k=re.subn(r'\[[A-D]\?\] (?=P\.?\s?T\.?\s?O|Turn over|SEAL|Space for)',r'(',t2); t=t2; n=st['filled']-k; tot['reverted']+=k; tot['filled']+=n
        open(f"{T}/{r['path']}.md",'w').write(t); r.update(conf=round(sum(sc)/len(sc),3) if sc else 0,low_pages=low,labels_inferred=n,chars=len(t)); r.pop('labels_unresolved',None)
    print(dict(tot))
    mv={}
    U='_unidentified/'; N='_not-assam-papers/'
    for p in ('DHS-Grade-III/freshersnow-1.pdf','Forest-Guard/freshersnow-1.pdf','Secretariat-JAA/freshersnow-1s5m2h.pdf','PNRD/freshersnow-1I7B7g.pdf'): mv[U+p]=N+p
    G='Gauhati-University-BEd-CET/undated/source/GU-BEd-CET_'; mv[G+'a.pdf']='Dibrugarh-University-BEd-CET/2018/source/DU-BEd-CET_2018_freshersnow.pdf'; mv[G+'b.pdf']=U+'Gauhati-University-BEd-CET/GU-BEd-CET_b.pdf'
    rows=list(csv.DictReader(open(D+'/manifest.csv')))
    for a,b in mv.items():
        for base,x in ((D,''),(T,'.md')):
            s,d=f'{base}/{a}{x}',f'{base}/{b}{x}'
            if os.path.exists(s) and not os.path.exists(d): os.makedirs(os.path.dirname(d),exist_ok=True); os.rename(s,d)
        for r in rows:
            if r['path']==a: r['path']=b
            if r['status']=='duplicate of '+a: r['status']='duplicate of '+b
        for r in I:
            if r['path']==a: r['path']=b
    with open(D+'/manifest.csv','w',newline='') as f: w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    json.dump(I,open('list_ocr_index.json','w'))
    X=[[r['path'],r['path']+'.md','rapidocr',r['pages'],r['conf'],r['low_pages'],r['labels_inferred'],r['chars']] for r in I]
    pg={r['path']:r['pages'] for r in rows}
    X+=[[p,p+'.md',m,pg.get(p,''),'','','',n] for p,m,n in json.load(open('list_text_index.json'))]
    with open(T+'/index.csv','w',newline='') as f: w=csv.writer(f); w.writerow('source,text,method,pages,mean_conf,low_conf_pages,labels_inferred,chars'.split(',')); w.writerows(sorted(X))
    print('index',len(X),'missing',sum(not os.path.exists(f'{T}/{x[1]}') for x in X),'low',sum(r['low_pages'] for r in I),'conf',round(sum(r['conf']*r['pages'] for r in I)/sum(r['pages'] for r in I),3))
