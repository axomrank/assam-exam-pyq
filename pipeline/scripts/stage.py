import json,os,re,shutil,hashlib,glob,subprocess
import pymupdf
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]); W=B+'/pipeline/work'; P=json.load(open(B+'/pipeline/plan.json'))
os.makedirs(W+'/scripts',exist_ok=True)
for f in ('extract.py','ocr.py','answers.py','taxonomy.py','taxonomy.json','answer_issues.json','editorial_revisions.json','question_corrections.json'): shutil.copy(f'{B}/assam-exam-pyq/scripts/{f}',W+'/scripts/')
for d in ('labels','solutions'): os.makedirs(f'{W}/scripts/{d}',exist_ok=True)
for f in ('answer_issues.json','editorial_revisions.json','question_corrections.json'): open(f'{W}/scripts/{f}','w').write('{}\n')
scan={x['path'] for x in json.load(open(B+'/ocr-tools/list_ocr_index.json'))}|set(json.load(open(B+'/ocr-tools/list_re.json'))); meta={};cov=[]
for o in P:
    if o['action']!='keep' or o['role']!='papers' or not o['name'].endswith('.pdf') or 'Mains' in o['exam']: continue
    code=re.sub(r'[^A-Za-z0-9-]+','-',o['name'][:-4]).strip('-'); code=re.sub(r'-(\d{6,8}|dated-.*|advt-.*)$','',code)
    d=f"{W}/exams/{o['exam']}/{o['cycle']}/source"; os.makedirs(d,exist_ok=True); src=f"{B}/{o['src']}"; dst=f'{d}/{code}.pdf'
    if not os.path.exists(dst): shutil.copy(src,dst)
    o['code']=code; isc=o['src'][10:] in scan; raw=open(src,'rb').read(); h=hashlib.sha256(raw).hexdigest()[:16]; s1=hashlib.sha1(raw).hexdigest()[:16]
    doc=pymupdf.open(src); ser=None
    if isc:
        c=f'{W}/.ocr_cache/{s1}'; os.makedirs(c,exist_ok=True)
        for i in range(len(doc)):
            j=json.load(open(f'{B}/ocr-tools/cache/{h}/p{i+1:03d}.json')); z=j.get('w',1)/doc[i].rect.width
            json.dump([[l[0]/z,l[1]/z,l[2]/z,l[3]/z,l[4],l[5]] for l in j['lines']],open(f'{c}/p{i+1:03d}.json','w'))
            if i<2 and not ser and j['lines']:
                hs=sorted(l[3]-l[1] for l in j['lines']); med=hs[len(hs)//2]
                cand=[(l[3]-l[1],l[4].strip()) for l in j['lines'] if re.fullmatch(r'[\[(]?[A-D][\])]?',l[4].strip()) and l[3]-l[1]>1.5*med and l[1]<.5*j['h']]
                m=re.search(r'(?i)(?:series|set|code)\s*[:\-]?\s*[\[(]?([A-D])\b',' '.join(l[4] for l in j['lines'][:40]))
                ser=re.sub(r'\W','',max(cand)[1]) if cand else (m[1].upper() if m else None)
    else:
        for i in range(min(2,len(doc))):
            sp=[(s['size'],s['text'].strip()) for b in doc[i].get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] if re.fullmatch(r'[A-L]',s['text'].strip()) and s['size']>16]
            if sp and not ser: ser=max(sp)[1]
    o['series']=ser; o['scan']=isc
    meta[f"{o['exam']}/{o['cycle']}/{code}"]=dict(paper_title=code,conducting_body='',booklet_set=ser,total_questions=200,language_order=['en'],source='',**({'mode':'ocr'} if isc else {}))
json.dump(meta,open(W+'/scripts/booklets.json','w'),indent=1); json.dump(P,open(B+'/pipeline/plan.json','w'),indent=0)
from collections import Counter; k=[o for o in P if 'code' in o]; print(len(k),'papers; scan',sum(o['scan'] for o in k),'series',Counter(o['series'] for o in k))
