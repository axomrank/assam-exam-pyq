"""Fill empty answers in dataset question JSON, then patch site data and CSVs.
usage: apply.py ANSWERS.json   where ANSWERS = {"Exam/Cycle/Paper": {"src": "...", "a": {"12": "B", ...}}}"""
import json,sys,os,re,csv,glob,collections
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; DS=B+'dataset/'; ST=B+'practice/'
LABEL={'official_final_key':'official final key','official_provisional_key':'official provisional key','ai_answer':'answered by Claude from general knowledge, not an official key'}
A=json.load(open(sys.argv[1])); cnt=collections.Counter()
cat=json.loads(re.sub(r'^window.PYQ_CATALOG=|;\s*$','',open(ST+'data/catalog.js').read()))
for k,v in A.items():
    e,c,p=k.split('/'); f=f'{DS}exams/{e}/{c}/questions/{p}.json'; Q=json.load(open(f)); ch={}
    for q in Q:
        a=v['a'].get(str(q['q_no']))
        if a and not q['answer'] and re.fullmatch(r'[A-D](,[A-D])*',a) and all(x in q['options'] or not q['options'] for x in a.split(',')):
            q['answer']=a; q['answer_source']=v['src']; ch[q['q_no']]=a; cnt[v['src']]+=1
    json.dump(Q,open(f,'w'),ensure_ascii=False,indent=1)
    pid=re.sub(r'[^A-Za-z0-9-]+','-',f'{e}-{c}-{p}'); js=f'{ST}data/papers/{pid}.js'
    if not os.path.exists(js) or not ch: continue
    s=open(js).read(); d=json.loads(s[s.index(',')+1:s.rindex(')')])
    for x in d['questions']:
        if x['n'] in ch and 'a' not in x: x['a']=ch[x['n']]; x['s']=LABEL[v['src']]
    open(js,'w').write(f'PYQ_PAPER({json.dumps(pid)},'+json.dumps(d,ensure_ascii=False,separators=(',',':'))+');\n')
    for p_ in cat:
        if p_['id']==pid:
            src={x.get('s') for x in d['questions'] if 'a' in x}; p_['answered']=sum('a' in x for x in d['questions'])
            off=any(s_ and s_.startswith('official') for s_ in src); ai=LABEL['ai_answer'] in src
            p_['key']='official' if off and not ai and len(src)<=2 else 'mixed' if off else 'ai' if ai and len(src)==1 else 'mixed' if src else 'none'
            p_['note']=re.sub(r'\s*No official key matched, so answers are not shown\.','',p_.get('note') or '').strip()
            if ai and 'Claude' not in p_['note']: p_['note']=(p_['note']+' Answers marked "answered by Claude" are not from an official key; verify before relying on them.').strip()
open(ST+'data/catalog.js','w').write('window.PYQ_CATALOG='+json.dumps(cat,ensure_ascii=False,separators=(',',':'))+';\n')
# CSVs from dataset JSON
rows=[];pp=[]
for f in sorted(glob.glob(DS+'exams/*/*/questions/*.json')):
    Q=json.load(open(f)); rows+=Q; e,c=f.split('/')[-4:-2]
    pp.append(dict(exam=e,cycle=c,paper=os.path.basename(f)[:-5],questions=len(Q),usable=sum(q['in_site'] for q in Q),answered=sum(bool(q['answer']) for q in Q),official=sum((q['answer_source'] or '').startswith('official') for q in Q),ai=sum(q['answer_source']=='ai_answer' for q in Q)))
F=['id','exam','cycle','paper','q_no','context','question','option_a','option_b','option_c','option_d','answer','answer_text','answer_source','text_source','has_visual','images','page','subject','topic','subtopic','flags','in_site']
with open(DS+'questions.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(F)
    for r in rows: w.writerow([r['id'],r['exam'],r['cycle'],r['paper'],r['q_no'],r['context'],r['question'],*[r['options'].get(x,'') for x in 'ABCD'],r['answer'],r['answer_text'],r['answer_source'],r['text_source'],int(r['has_visual']),'|'.join(r['images']),r['page'],r['subject'],r['topic'],r['subtopic'],'|'.join(r['flags']),int(r['in_site'])])
with open(DS+'catalog.csv','w',newline='') as fh: w=csv.DictWriter(fh,fieldnames=pp[0].keys()); w.writeheader(); w.writerows(pp)
print(dict(cnt),'site answered',sum(p['answered'] for p in cat),'of',sum(p['n'] for p in cat))
