"""Convert PDFs with a text layer using MarkItDown, falling back to pdftotext. Resumable."""
import json,os,sys,subprocess,re
from concurrent.futures import ProcessPoolExecutor,as_completed
def one(a):
    p,D,O=a; s=os.path.join(D,p); q=os.path.join(O,p+'.md')
    if os.path.exists(q) and os.path.getsize(q)>0: m=re.match(r'<!-- method: (\S+)',open(q).readline()); return p,(m[1] if m else '?'),os.path.getsize(q)
    meth='markitdown'
    try:
        from markitdown import MarkItDown
        t=MarkItDown(enable_plugins=False).convert_local(s).text_content or ''
    except Exception as e: t=''
    r=subprocess.run(['pdftotext','-layout',s,'-'],capture_output=True,timeout=300).stdout.decode('utf8','replace')
    n=lambda x:len(re.findall(r'[A-Za-z]{2,}',x))
    if n(t)<.8*n(r): t,meth=r,'pdftotext'
    os.makedirs(os.path.dirname(q),exist_ok=True); open(q+'.tmp','w').write(f'<!-- method: {meth} -->\n\n'+t); os.replace(q+'.tmp',q)
    return p,meth,len(t)
if __name__=='__main__':
    lst,D,O,n=sys.argv[1:5]; T=json.load(open(lst)); R=[]
    with ProcessPoolExecutor(int(n)) as ex:
        for f in as_completed([ex.submit(one,(p,D,O)) for p in T]):
            try: R.append(f.result())
            except Exception as e: print('ERR',str(e)[:100],flush=True)
    json.dump(R,open('list_text_index.json','w')); from collections import Counter; print('done',len(R),Counter(r[1] for r in R))
