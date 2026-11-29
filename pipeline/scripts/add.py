"""add.py PAPERKEY "1A 2B 3- ..."  -> appends to pipeline/ai_answers.json ('-' = skipped)"""
import json,sys,os,re
f='pipeline/ai_answers.json'; D=json.load(open(f)) if os.path.exists(f) else {}
d=D.setdefault(sys.argv[1],{'src':'ai_answer','a':{}})
for t in sys.argv[2].split():
    m=re.fullmatch(r'(\d+)([A-D]|-)',t)
    if m and m[2]!='-': d['a'][m[1]]=m[2]
json.dump(D,open(f,'w')); print(sys.argv[1],len(d['a']),'total',sum(len(v['a']) for v in D.values()))
