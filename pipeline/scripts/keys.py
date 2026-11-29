"""Match official keys to papers and parse them per booklet series -> pipeline/keys.json"""
import json,re,os,hashlib,collections,sys
import pymupdf
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; P=json.load(open(B+'pipeline/plan.json'))
def base(o): return 'downloads/'+o['src'][10:]
def lines(src):
    raw=open(B+src,'rb').read(); h=hashlib.sha256(raw).hexdigest()[:16]; d=pymupdf.open(B+src); out=[]
    for i in range(len(d)):
        c=f'{B}ocr-tools/cache/{h}/p{i+1:03d}.json'
        if os.path.exists(c): L=json.load(open(c))['lines']; out.append([l[:5] for l in L])
        else: out.append([[w[0],w[1],w[2],w[3],w[4]] for w in d[i].get_text('words')])
    return out
def rows(L):
    L=sorted(L,key=lambda l:((l[1]+l[3])/2,l[0])); R=[]
    for l in L:
        y=(l[1]+l[3])/2
        if R and abs(y-R[-1][0])<.5*max(4,l[3]-l[1]): R[-1][1].append(l)
        else: R.append([y,[l]])
    return [[t for l in sorted(r[1]) for t in re.split(r'\s+',l[4].strip()) if t] for r in R]
def parse(src,name):
    S=collections.defaultdict(dict); fn=re.search(r'(?:_|-)([A-D])(?:_\d+\w*)?\.\w+$',name)
    for L in lines(src):
        R=rows(L); txt=' '.join(' '.join(r) for r in R); s=sorted(set(re.findall(r'(?i)\bSeries?\s*[:\-.]*\s*["“]?([A-D])\b',txt))); s=[x.upper() for x in s]
        wide=0; tmp={k:{} for k in 'ABCD'}; pairs={}
        for r in R:
            r=[t.strip('.|:()') for t in r]
            j=0
            while j<len(r):
                if re.fullmatch(r'\d{1,3}',r[j]) and 1<=int(r[j])<=200:
                    k=j+1; a=[]
                    while k<len(r) and re.fullmatch(r'[A-D]|[Dd]eleted|\*|X|Bonus|-',r[k]): a.append(r[k]); k+=1
                    if len(a)==4:
                        wide+=1
                        for q,v in zip('ABCD',a):
                            if v in 'ABCD': tmp[q][int(r[j])]=v
                    elif len(a)==1 and a[0] in 'ABCD': pairs[int(r[j])]=a[0]
                    j=max(k,j+1)
                else: j+=1
        if wide>=8:
            for q in 'ABCD': S[q].update(tmp[q])
        elif len(pairs)>=15:
            if len(s)==1: S[s[0]].update({**pairs,**S[s[0]]})
            elif not s and fn: S[fn[1]].update(pairs)
            elif not s: S['?'].update({**pairs,**S['?']})
    return {k:v for k,v in S.items() if len(v)>=15}
SUB=[('gk',r'gk|g_?k(?=_)|general_?know|knowled|gstu|gstud|(?<![a-z])gs(?![a-z])|general_?stud'),('gsci',r'gscience|gen_?sci|gsc(?![a-z])|(?<![a-z])agsc'),('eng',r'english|(?<![a-z])eng?(?=[_.]|$)|geng'),('math',r'math'),('stat',r'statist|stats|(?<![a-z])stat(?=s)'),('eco',r'(?<![a-z])eco|economics'),('acc',r'account(?!s)'),('bot',r'botany'),('zoo',r'zoo'),('chem',r'chem(?!.*ical_?ex)'),('phy',r'phys(?!_psy)'),('geo',r'geolog'),('hort',r'horti'),('agri',r'agri(?!.*_eng)'),('forest',r'forestry'),('env',r'env|evn|evs'),('vet',r'vet|vsc'),('comp',r'comp_(app|sci)|comp_sci|computer_(app|sci)'),('anth',r'anthro'),('child',r'child_?dev'),('home',r'homesc'),('social',r'social_?work'),('socio',r'sociology'),('edu',r'edu_?psy'),('phil',r'philos'),('crim',r'criminol'),('lab',r'lab_?so'),('nutri',r'nutrit'),('bio',r'(?<![a-z])bio'),('tox',r'toxi'),('sero',r'sero'),('inst',r'instr|_inst_|instrum'),('drug',r'drugs'),('expl',r'expl'),('docs',r'ques_docs'),('law',r'law-?_?i(?=_)'),('hr',r'(?<![a-z])hr(?=_gs|_apdcl|_11|_paper)'),('p1',r'gs_i(?=[_.])|paper-i(?=[_.])|paper_i(?=[_.])'),('p2',r'gs_ii(?=[_.])|paper-ii(?=[_.])|paper_ii(?=[_.])|ga-ii|ga_ii'),('dir',r'direct|_dir_'),('reg',r'regi')]
def subj(n,exam):
    n=re.sub(r'\.\w+$','',n).lower().replace('&','_')+'_'
    n=re.sub(r'forest_ranger|soil_con(serv)?\w*|legal_metro\w*|exam_paper|question_paper|insp_stat(?=_)|inspector_statistics|general_eng\w*|gen_eng(?=_)|civil_eng|mech_eng|_ge(?=_)','_' if 'stat' in exam.lower() or 'forest' in exam.lower() or 'soil' in exam.lower() else lambda m:'_' if not re.match('gen',m[0]) else m[0],n) if True else n
    return frozenset(k for k,r in SUB if re.search(r,n))
K=[o for o in P if o['action']=='keep' and o['role']=='answer_keys']; out={};stat=collections.Counter()
for o in P:
    if 'code' not in o or not o['name'].endswith('.pdf'): continue
    ks=[k for k in K if (k['exam'],k['cycle'])==(o['exam'],o['cycle'])]
    if not ks: continue
    n=os.path.basename(o['src']); a=subj(n,o['exam']); sib=[x for x in P if 'code' in x and (x['exam'],x['cycle'])==(o['exam'],o['cycle'])]; m=0
    if o['exam']=='TET': ch=[]
    elif len(sib)==1 and len({subj(k['name'],o['exam']) for k in ks})==1: ch=ks; m=9
    else:
        ch=[k for k in ks if a and subj(k['name'],o['exam'])==a]; m=len(a)
        if len(ch)>1:
            st={re.sub(r'[-_][A-D](?=[-_.])','',k['name']) for k in ch}
            if len(st)>1:
                fin=[k for k in ch if re.search(r'(?i)final|updated',k['name'])]; ch=fin if len(fin)==1 else []
        if not ch:
            # two-way unique overlap
            c=[k for k in ks if a&subj(k['name'],o['exam'])-{'p1','p2'}]
            if len(c)==1 and not [x for x in sib if x is not o and subj(os.path.basename(x['src']),o['exam'])&subj(c[0]['name'],o['exam'])-{'p1','p2'}]: ch=c
    MAN={('APSC-CCE-Prelims/2022','GS-I'):'AnsKey_CCEP_2022_GS_I.',('APSC-CCE-Prelims/2022','GS-II'):'AnsKey_CCEP_2022_GS_II.',('APSC-CCE-Prelims/2020','GS-I'):'2020_GS_I_',('APSC-CCE-Prelims/2020','GS-II'):'2020_GS_II_',('APSC-Cultural-Development-Officer/2023','CDO-GS'):'anskey_CDO',('APSC-Forensic-Scientific-Officer/2023','Bio-GS-JSO-26-2023'):'Bio_GS_JSO',('APSC-Forensic-Scientific-Officer/2023','Bio-GS-SO-26-2023'):'Bio_GS_SO',('APSC-Forensic-Scientific-Officer/2023','Ques-Docs-SO-26-2023'):'Ques_Docs',('APSC-Chemical-Examiner/2023','GA-Acts-Rules-CHEX-27-2023'):'Paper-II_GA',('APSC-Chemical-Examiner/2023','Chem-SophIns-CHEX-27-2023'):'Paper-I_Chem',('APSC-Inspector-of-Statistics/2025','QP-Insp-Stat-GK-03-2025'):'inspector_statistics',('APSC-Forensic-Scientific-Officer/2025','Sci-Offic-Bio-GS-Directorate-01-2025'):'Dir_01_2025_Bio',('APSC-Forensic-Scientific-Officer/2025','Sci-Offic-Bio-GS-RegiLab-01-2025'):'Regional_Lab_01_2025_Bio',('APSC-Forensic-Scientific-Officer/2025','Sci-Offic-Toxi-GS-Directr-01-2025'):'Toxicology',('APSC-Forensic-Scientific-Officer/2025','Sci-Offic-Inst-GS-RegionalLab-01-2025'):'Instrumnt',('APSC-Junior-Administrative-Assistant/2024','Question-Paper-GS-JAA-24-2024'):'JAA_AnswerKey'}
    mk=MAN.get((o['exam']+'/'+o['cycle'],o['code']))
    if mk: ch=[k for k in ks if mk in k['name']]; stat['manual']+=len(ch)
    S={}
    for k in ch:
        try:
            for s,v in parse(base(k),k['name']).items(): (S.setdefault(s,{}).update(v) if s!='?' else None)
        except Exception as e: stat['err']+=1
    stat['matched' if ch else 'nomatch']+=1; stat['parsed' if S else 'unparsed']+=bool(ch)
    out[f"{o['exam']}/{o['cycle']}/{o['code']}"]=dict(files=[k['name'] for k in ch],series=S,score=m)
json.dump(out,open(B+'pipeline/keys.json','w')); print(dict(stat))
if len(sys.argv)>1:
    for k,v in out.items(): print(k[-42:],round(v['score'],1),[f[:34] for f in v['files']][:2],{s:len(x) for s,x in v['series'].items()})
