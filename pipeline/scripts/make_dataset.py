import json,re,os,csv,shutil,glob,collections,hashlib,sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; W=B+'pipeline/work/'; R=B+'assam-exam-pyq/'; DS=B+'dataset/'; ST=B+'practice/'
P=json.load(open(B+'pipeline/plan.json')); PUB=[];CAT=[];ALL=[];jobs=[];drop=collections.Counter()
def link(a,b):
    os.makedirs(os.path.dirname(b),exist_ok=True)
    if os.path.exists(b): return
    try: os.link(a,b)
    except OSError: shutil.copy2(a,b)
# 1. files
for o in P:
    if o['action']!='keep': continue
    d=f"{DS}exams/{o['exam']}/{o['cycle']}/"; n=o.get('code') and o['code']+'.pdf' or re.sub(r'\s+','_',o['name'])
    if o['role']=='data': continue
    link(B+o['src'],d+(o['role'] if o['role']!='partial' else 'papers')+'/'+n)
    t=B+'text/'+o['src'][10:]+'.md'
    if os.path.exists(t): link(t,d+'text/'+('key_' if o['role']=='answer_keys' else '')+n+'.md')
for f in glob.glob(R+'exams/*/*/source/**/*.*',recursive=True):
    e,c=f[len(R)+6:].split('/')[:2]; k='answer_keys' in f; link(f,f"{DS}exams/{e}/{c}/{'answer_keys' if k else 'papers'}/{os.path.basename(f)}")
# 2. questions
def clean(t,L=None):
    t=re.sub(r'(?i)\b(adda ?247|freshers ?now|get it on|goo?g?le play|download the app|lh2eppa?)\b','',t or ''); t=re.sub(r'\[\s*P\.?\s*T\.?\s*O\.?\s*\]?|/?\b[A-Z]{2,}/[A-Z]+-\d+/\S+\s*\d*\s*$','',t)
    if L:
        t=re.sub(r'^\s*(?:\(\s*\)|[\)\]]|\((?=[A-Za-z0-9 ][^)]*$))\s*','',t)
        if len(t)>3 and t[0]==L and t[1].isupper() and t[2].islower(): t=t[1:]
        t=re.sub(r'\s+',' ',t)
    return re.sub(r'[ \t]{2,}',' ',t).strip()
BADT=re.compile(r'[$\\{}∞]|[^\x00-\x7f–—‘’“”₹°²³½¼¾×÷±·•…αβγδθλμπσωΩΔ√≤≥≠→éèā₀-₉⁰-⁹⁻⁺ঀ-৿]')
def flag(q):
    s=q['question']+' '+' '.join(q['options'].values()); f=[]
    if len(q['options'])<4 or not all(q['options'].values()): f.append('options_incomplete')
    if len(set(q['options'].values()))<len(q['options']): f.append('options_repeat')
    if BADT.search(s): f.append('symbols')
    if any(len(v)>180 for v in q['options'].values()) or len(q['question'])>1800: f.append('possibly_merged')
    if len(q['question'])<12: f.append('question_short')
    if re.search(r'(?i)given figure|following figure|diagram|figure below|shown below|column[- ]?i\b|list[- ]?i\b|the passage|the table|the graph|the chart|adjoining',s): f.append('layout')
    if re.search(r'(?<![a-z])(\d+ ?[-–+=/] ?\d+ ?){3,}|[=√∫Σ∑]',s): f.append('math')
    return f
def emit(exam,cycle,code,title,qs,src,keytype,note,imgbase):
    pid=re.sub(r'[^A-Za-z0-9-]+','-',f'{exam}-{cycle}-{code}'); out=[];site=[]
    for q in qs:
        im=[]
        for i,x in enumerate(q.get('_img',[])):
            rel=f"{pid}/q{q['q_no']:03d}{'-'+str(i) if i else ''}.webp"; im.append((x,rel))
        scan=q['text_source']=='ocr'; fl=q['flags']
        need=bool(im) and (q['has_visual'] or (scan and bool(fl)))
        pubable=(len(q['options'])==4 and all(q['options'].values()) and (not scan or not set(fl)&{'options_repeat','possibly_merged','question_short'})) or need or (q.get('answer_text') and not q['options'])
        q['images']=[f'images/{r}' for _,r in im] if need else []
        if need: jobs.extend((a,f"{DS}exams/{exam}/{cycle}/images/{r}",f"{ST}img/{r}") for a,r in im)
        rec={k:v for k,v in q.items() if not k.startswith('_')}; rec['in_site']=bool(pubable); out.append(rec); ALL.append(rec)
        if not pubable: drop[','.join(fl) or 'other']+=1; continue
        s={'k':str(q['q_no']),'n':q['q_no'],'q':q['question']}
        if q['options']: s['o']=q['options']
        if q['answer']: s['a']=q['answer']
        if q.get('answer_text') and not q['answer']: s['t']=q['answer_text']
        if q.get('context'): s['c']=q['context']
        if need: s['g']=[f'img/{r}' for _,r in im]
        if scan and fl and set(fl)-{'layout','math'} : s['r']=1
        if q.get('answer_note') and q['answer_source'] in('worked_solution','editorial_solution'): s['x']=q['answer_note']
        src_={'official_final_key':'official final key','official_provisional_key':'official provisional key','worked_solution':'worked solution, not an official key','editorial_solution':'edited practice question, not official','third_party_memory_based':'memory-based, unofficial'}.get(q['answer_source'])
        if src_: s['s']=src_
        site.append(s)
    seen=set()
    for i,s in enumerate(site):
        if s['k'] in seen: s['k']+=f'x{i}'
        seen.add(s['k'])
    d=f'{DS}exams/{exam}/{cycle}/questions'; os.makedirs(d,exist_ok=True); json.dump(out,open(f'{d}/{code}.json','w'),ensure_ascii=False,indent=1)
    live=len(site)>=15
    if live:
        os.makedirs(ST+'data/papers',exist_ok=True); open(f'{ST}data/papers/{pid}.js','w').write(f'PYQ_PAPER({json.dumps(pid)},'+json.dumps({'questions':site},ensure_ascii=False,separators=(',',':'))+');\n')
        CAT.append(dict(id=pid,exam=exam,cycle=str(cycle),title=title,n=len(site),answered=sum('a' in s for s in site),key=keytype,note=note,rank=rank(exam)))
    else: drop['paper under 10 usable']+=0
    PUB.append(dict(exam=exam,cycle=cycle,paper=code,title=title,questions=len(out),usable=sum(r['in_site'] for r in out),answered=sum(bool(r['answer']) for r in out),key=keytype,in_site=live,source=src))
TOP=['ADRE','APSC-CCE-Prelims','Assam-Police-SI','Assam-Police-Constable','Assam-Police-Written-Test','TET','HS-TET','TET-cum-Recruitment','Gauhati-High-Court-JAA','Secretariat-JAA','PNRD','DHS-Grade-III','DME','Forest-Guard','Dibrugarh-University-BEd-CET','Gauhati-University-BEd-CET','APDCL-AAO']
rank=lambda e:TOP.index(e) if e in TOP else 50
SUBT=[('Agricul|AGRI|ADO-Agri','Agriculture'),('Accountancy','Accountancy'),('Anthrop','Anthropology'),('Botany','Botany'),('Zoology','Zoology'),('Chem-Soph','Chemistry and Instruments'),('GA-Acts','General Awareness and Acts'),('Chem','Chemistry'),('Physics','Physics'),('Geolog','Geology'),('Horti','Horticulture'),('Forestry','Forestry'),('Env','Environmental Science'),('Vet|Vsc','Veterinary Science'),('Comp-App','Computer Application'),('(?i)math','Mathematics'),('STATS|Stats|Statistics-QP|Statistics-Advt|Part-II-Statistics','Statistics'),('Insp-Stat-Eco|ARO-ECO|Eco-CDPO|Economics','Economics'),('Child-Dev','Child Development'),('Criminol','Criminology'),('EduPsych','Education and Psychology'),('HomeSc','Home Science'),('LabSo','Labour and Social Welfare'),('Nutri','Nutrition'),('Philos','Philosophy'),('SocialW','Social Work'),('Sociol','Sociology'),('Bio-','Biology'),('Toxi','Toxicology'),('Sero','Serology'),('Instr|Sci-Offic-Inst','Instrumentation'),('Drugs','Drugs and Narcotics'),('Expl','Explosives'),('Ques-Docs','Questioned Documents'),('Law-I','Law'),('-HR-','Human Resource'),('GScience','General Science'),('SCR-QP-ENG|English|GenEng|Gen-Eng|Eng-CDPO','General English')]
def title(exam,code):
    if exam in TOP or re.match(r'^(GS-I|GS-II|GS)$',code): return re.sub(r'\bP(\d)\b',r'Paper \1',code).replace('-',' ').replace('Set1 SeriesA','Set 1').replace('Set2 SeriesA','Set 2')
    if 'HR-GS' in code or code.startswith('General-Studies-General-English') or 'JE-GeneralStudies' in code: return 'General Studies'
    has=re.search(r'(^|-)(GS|GK|GStu)(-|$)|General-Know|GA-II',code)
    for r,t in SUBT:
        if re.search(r,code): return t+(' and General Studies' if has and exam=='APSC-Forensic-Scientific-Officer' else '') if not(has and t in('Agriculture','General English') and not re.search('ADO-Agri|Agriculture',code)) else 'General Studies'+(' and English' if re.search('GE|Eng',code) else '')
    if re.search(r'Regi',code): return 'Regional Lab'
    m=re.search(r'Paper-(I+)\b',code); return ('General Studies' if has else 'Paper'+(' '+m[1] if m else ''))+(' and English' if re.search(r'GS-GE|General-Eng|Gen-Eng|GS-Eng',code) else '')
meta={}
used=collections.Counter()
for o in P:
    if 'code' not in o: continue
    k=f"{o['exam']}/{o['cycle']}/{o['code']}"; raw=json.load(open(W+'out/'+k.replace('/','__')+'.json')); qs=[]
    for q in raw:
        opt={l:clean(v,l if o['scan'] else None) for l,v in (q.get('options') or {}).items()}; qq=dict(id=f"{o['exam']}-{o['cycle']}-{o['code']}-Q{q['q_no']:03d}",exam=o['exam'],cycle=o['cycle'],paper=o['code'],q_no=q['q_no'],context=q.get('context') and clean(q['context']),question=clean(q.get('question')),options=opt,answer=q.get('answer'),answer_text=None,answer_note=None,answer_source=q.get('answer_source'),has_visual=bool(q.get('has_visual')) and not o['scan'],text_source='ocr' if o['scan'] else 'pdf_text',page=q.get('page'),series=o.get('series'),subject='',topic='',subtopic='')
        qq['_img']=[p for p in (W+i for i in q.get('images',[])) if os.path.exists(p)]; qq['flags']=flag(qq); qs.append(qq)
    a=sum(bool(q['answer']) for q in qs); t=title(o['exam'],o['code']); used[(o['exam'],o['cycle'],t)]+=1
    if used[(o['exam'],o['cycle'],t)]>1: t+=f" ({used[(o['exam'],o['cycle'],t)]})"
    note='Read from a scan. Check the printed paper before relying on it.' if o['scan'] else ''
    if not a: note=(note+' No official key matched, so answers are not shown.').strip()
    if o['exam']=='Assam-Police-Written-Test': note='Other sites label this paper Commando Constable 2019, Constable 2020 or SI 2019. The booklet does not name the post. '+note
    if 'memory' in o['src']: note='Memory-based copy, not the official paper. '+note
    if o['exam']=='TET' and o['cycle']=='2012': note='Unverified third-party copy. '+note
    emit(o['exam'],o['cycle'],o['code'],t,qs,o['src'],('unofficial' if 'memory' in o['src'] else 'official') if a else 'none',note,None)
for f in sorted(glob.glob(R+'exams/*/*/data/*.json')):
    e,c=f[len(R)+6:].split('/')[:2]; code=os.path.basename(f)[:-5]; qs=[]
    for q in json.load(open(f)):
        qq=dict(id=q['id'],exam=e,cycle=c,paper=code,q_no=q['q_no'],context=q.get('context'),question=q['question'],options=q['options'],answer=q['answer'],answer_text=None,answer_note=q.get('answer_note'),answer_source=q['answer_source'],has_visual=q['has_visual'],text_source=q['text_source'],page=q['page'],series=q['booklet_set'],subject=q['subject'],topic=q['topic'],subtopic=q['subtopic'])
        qq['_img']=[p for p in (R+i for i in q['images']) if os.path.exists(p)]; qq['flags']=flag(qq)+(['needs_review'] if q['needs_review'] else []); qs.append(qq)
    src={q['answer_source'] for q in qs}; kt='official' if all(s and s.startswith('official') for s in src) else 'mixed' if any(s and s.startswith('official') for s in src) else 'unofficial'
    emit(e,c,code,re.sub(r'^G(\d)-P(\d)-',r'Grade \1 Paper \2 ',code).replace('-',' '),qs,f[len(R):],kt,'Answers are worked solutions, not an official key.' if kt!='official' else '',None)
for f in sorted(glob.glob(B+'downloads/Gauhati-University-BEd-CET/*/data/*.json')) or sorted(glob.glob(DS+'exams/Gauhati-University-BEd-CET/*/raw/*.json')):
    c=f.split('/')[-3]; link(f,f'{DS}exams/Gauhati-University-BEd-CET/{c}/raw/{os.path.basename(f)}'); qs=[]
    for q in json.load(open(f)):
        qq=dict(id=q['id'],exam=q['exam'],cycle=c,paper='Memory-based',q_no=q['seq'],context=q.get('section'),question=q['question'],options=q['options'] if len(q['options'])==4 else {},answer=q['answer'] if len(q['options'])==4 else None,answer_text=q['answer_text'],answer_note=None,answer_source='third_party_memory_based',has_visual=False,text_source='html',page=None,series=None,subject='',topic='',subtopic=''); qq['flags']=q['flags']; qs.append(qq)
    emit('Gauhati-University-BEd-CET',c,'Memory-based','Memory based',qs,f,'unofficial','Memory-based questions from a third-party site, not the official paper.',None)
def webp(j):
    a,b,c=j
    if not os.path.exists(b):
        os.makedirs(os.path.dirname(b),exist_ok=True); im=Image.open(a).convert('L')
        if im.width>900: im=im.resize((900,round(im.height*900/im.width)),Image.LANCZOS)
        im.save(b,'WEBP',quality=45,method=4)
    link(b,c)
with ThreadPoolExecutor(12) as ex: list(ex.map(webp,jobs))
CAT.sort(key=lambda p:(p['rank'],p['exam'],p['cycle'],p['title'])); open(ST+'data/catalog.js','w').write('window.PYQ_CATALOG='+json.dumps(CAT,ensure_ascii=False,separators=(',',':'))+';\n')
with open(DS+'catalog.csv','w',newline='') as f: w=csv.DictWriter(f,fieldnames=PUB[0].keys()); w.writeheader(); w.writerows(sorted(PUB,key=lambda p:(p['exam'],str(p['cycle']),p['paper'])))
F=['id','exam','cycle','paper','q_no','context','question','option_a','option_b','option_c','option_d','answer','answer_text','answer_source','text_source','has_visual','images','page','subject','topic','subtopic','flags','in_site']
with open(DS+'questions.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(F)
    for r in ALL: w.writerow([r['id'],r['exam'],r['cycle'],r['paper'],r['q_no'],r['context'],r['question'],*[r['options'].get(x,'') for x in 'ABCD'],r['answer'],r['answer_text'],r['answer_source'],r['text_source'],int(r['has_visual']),'|'.join(r['images']),r['page'],r['subject'],r['topic'],r['subtopic'],'|'.join(r['flags']),int(r['in_site'])])
ids=collections.Counter(r['id'] for r in ALL); print('records',len(ALL),'dup ids',sum(v>1 for v in ids.values()),'in site',sum(p['n'] for p in CAT),'papers in site',len(CAT),'exams',len({p['exam'] for p in CAT}),'answered in site',sum(p['answered'] for p in CAT),'images',len(jobs)); print('not usable',drop.most_common(5)); print('dataset papers',len(PUB),'not in site',sum(not p['in_site'] for p in PUB))
open(B+'pipeline/titles.txt','w').write('\n'.join(f"{p['exam']} {p['cycle']} | {p['title']} | {p['n']}/{p['answered']}" for p in CAT))
