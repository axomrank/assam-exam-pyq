import sys,os,json,glob,traceback
from concurrent.futures import ProcessPoolExecutor
W='pipeline/work'; sys.path.insert(0,W+'/scripts')
def one(p):
    try:
        import extract,io,contextlib
        with contextlib.redirect_stdout(io.StringIO()): q,m=extract.extract(p)
        extract.write_outputs(q,p); return p,len(q),None
    except Exception as e: return p,0,traceback.format_exc()[-160:]
if __name__=='__main__':
    L=sys.argv[1:] or glob.glob(W+'/exams/*/*/source/*.pdf')
    with ProcessPoolExecutor(8) as ex: R=list(ex.map(one,L))
    json.dump(R,open(W+'/extract_log.json','w')); print(len(R),'ok',sum(r[1]>0 for r in R),'questions',sum(r[1] for r in R))
    for p,n,e in R:
        if n<25: print(n,p.split('exams/')[1][:80],(e or '').replace('\n',' ')[-75:])
