import json,random,sys
random.seed(int(sys.argv[2])); k=int(sys.argv[3])
R=json.load(open('pipeline/work/build.json'))
def show(r):
    Q=[q for q in json.load(open('pipeline/work/out/'+r['key'].replace('/','__')+'.json')) if (q['answer'] or 'x') in 'ABCD' and len(q['options'])==4 and all(q['options'].values()) and 25<len(q['question'])<110 and all(len(v)<32 for v in q['options'].values())]
    print('##',r['ser'],r['key'][-46:],r['ans'])
    for q in random.sample(Q,min(k,len(Q))): print('-',q['question'].replace('\n',' ')[:105],'|',' / '.join(q['options'].values()),'=>',q['options'][q['answer']])
S=[r for r in R if r['ans']>20 and ((r['ser'] in('B','C','D'))==(sys.argv[1]=='x'))]
if sys.argv[1]!='x': S=random.sample(S,int(sys.argv[4]))
for r in S: show(r)
