"""OCR scanned PDFs/images to Markdown (RapidOCR, English). Resumable: one JSON per page in cache/.
usage: ocr_scan.py LIST.json DOWNLOADS OUT CACHE WORKERS"""
import json,os,sys,hashlib,time
from concurrent.futures import ProcessPoolExecutor,as_completed
_e=None
def engine():
    global _e
    if _e is None:
        from rapidocr import LangRec,ModelType,OCRVersion,RapidOCR
        _e=RapidOCR(params={"Rec.lang_type":LangRec.EN,"Rec.ocr_version":OCRVersion.PPOCRV5,"Rec.model_type":ModelType.MOBILE,"Global.log_level":"error","EngineConfig.onnxruntime.intra_op_num_threads":2,"EngineConfig.onnxruntime.inter_op_num_threads":1})
    return _e
def page(a):
    src,i,cf=a
    if os.path.exists(cf): return 'cached'
    import numpy as np,pymupdf
    try:
        d=pymupdf.open(src); p=d[i]; r=p.rect
        z=min(200/72,2600/max(r.width,r.height)); z=max(z,1600/max(r.width,r.height))
        px=p.get_pixmap(matrix=pymupdf.Matrix(z,z),colorspace=pymupdf.csRGB,alpha=False)
        img=np.frombuffer(px.samples,dtype=np.uint8).reshape(px.height,px.width,3)[:,:,::-1].copy()
        best=None
        res=engine()(img); L=[]
        for b,t,s in zip(res.boxes if res.boxes is not None else [],res.txts or [],res.scores or []):
            xs=[float(q[0]) for q in b]; ys=[float(q[1]) for q in b]; L.append([min(xs),min(ys),max(xs),max(ys),t,round(float(s),3)])
        out={'w':px.width,'h':px.height,'lines':L}
    except Exception as e: out={'error':str(e)[:200],'lines':[]}
    os.makedirs(os.path.dirname(cf),exist_ok=True); json.dump(out,open(cf+'.tmp','w'),ensure_ascii=False); os.replace(cf+'.tmp',cf)
    return 'ok' if 'error' not in out else 'err'
def rows(L):
    L=sorted(L,key=lambda l:((l[1]+l[3])/2,l[0])); R=[]
    for l in L:
        y=(l[1]+l[3])/2
        if R and abs(y-R[-1][0])<0.5*(l[3]-l[1]): R[-1][1].append(l)
        else: R.append([y,[l]])
    return [sorted(r[1]) for r in R]
def order(o,key):
    L=o['lines']; W=o.get('w',1)
    if not L: return []
    if key: return [' | '.join(l[4] for l in r) for r in rows(L)]
    m=W/2; cross=[l for l in L if l[0]<m-.04*W and l[2]>m+.04*W]; le=[l for l in L if l[2]<=m+.04*W]; ri=[l for l in L if l[0]>=m-.04*W and l not in le]
    if len(L)>14 and len(cross)<.2*len(L) and len(le)>.25*len(L) and len(ri)>.25*len(L):
        top=min((l[1] for l in le+ri)); out=[]
        for grp in ([c for c in cross if c[3]<=top+20],le,ri,[c for c in cross if c[3]>top+20]): out+=['  '.join(l[4] for l in r) for r in rows(grp)]
        return out
    return ['  '.join(l[4] for l in r) for r in rows(L)]
def main():
    lst,D,O,C,n=sys.argv[1:6]; T=json.load(open(lst)); import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False); jobs=[];files=[]
    for p in T:
        s=os.path.join(D,p)
        try: k=len(pymupdf.open(s))
        except Exception as e: print('OPENFAIL',p,flush=True); continue
        h=hashlib.sha256(open(s,'rb').read()).hexdigest()[:16]; fs=[(s,i,f'{C}/{h}/p{i+1:03d}.json') for i in range(k)]; files.append((p,fs)); jobs+=fs
    t=time.time();c={}
    with ProcessPoolExecutor(int(n)) as ex:
        for j,f in enumerate(as_completed([ex.submit(page,a) for a in jobs]),1):
            r=f.result(); c[r]=c.get(r,0)+1
            if j%200==0: print(j,len(jobs),c,round(time.time()-t),flush=True)
    idx=[]
    for p,fs in files:
        key='answer_keys' in p; md=[];sc=[];low=0;er=0
        for _,i,cf in fs:
            o=json.load(open(cf)); er+='error' in o; s=[l[5] for l in o['lines']]; sc+=s; low+=bool(not s or sum(s)/len(s)<.85)
            md.append(f'<!-- page {i+1} -->\n\n'+'\n'.join(order(o,key)))
        q=os.path.join(O,p+'.md'); os.makedirs(os.path.dirname(q),exist_ok=True); open(q,'w').write('\n\n'.join(md)+'\n')
        idx.append(dict(path=p,method='rapidocr',pages=len(fs),conf=round(sum(sc)/len(sc),3) if sc else 0,low_pages=low,errors=er,chars=sum(map(len,md))))
    json.dump(idx,open(os.path.splitext(lst)[0]+'_index.json','w')); print('done',c,round(time.time()-t),'s',len(idx),'files',flush=True)
if __name__=='__main__': main()
