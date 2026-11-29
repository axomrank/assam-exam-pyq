"""Print unanswered usable questions compactly. usage: dump.py LIST|PAPERKEY [start] [count]"""
import json,sys,re,glob,os
B='dataset/exams/'
def todo(f):
    return [q for q in json.load(open(f)) if q['in_site'] and not q['answer'] and not q['answer_text'] and len(q['options'])==4 and sum(bool(v) for v in q['options'].values())>=3]
if sys.argv[1]=='LIST':
    t=0
    for f in sorted(glob.glob(B+'*/*/questions/*.json')):
        n=len(todo(f))
        if n: t+=n; print(n,f[len(B):-5].replace('/questions',''))
    print('total',t); sys.exit()
e,c,p=sys.argv[1].split('/'); Q=todo(f'{B}{e}/{c}/questions/{p}.json'); s=int(sys.argv[2]) if len(sys.argv)>2 else 0; n=int(sys.argv[3]) if len(sys.argv)>3 else 999
cl=lambda x,k:re.sub(r'\s+',' ',x or '')[:k]
for q in Q[s:s+n]:
    ctx=('['+cl(q['context'],110)+'] ') if q.get('context') else ''
    print(f"{q['q_no']}. {ctx}{cl(q['question'],190)} | "+' | '.join(f"{k}){cl(v,40)}" for k,v in q['options'].items()))
