"""Merge model answers (lines `id<TAB>LETTER`) into dataset question JSON as ai_answer,
only where no answer exists, and record them in pipeline/ai_answers.json.
usage: python merge_ai_answers.py FILE.ans [...]"""
import json, glob, sys, collections, os
B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; DS = B + 'dataset/'; AJ = B + 'pipeline/ai_answers.json'
A = {}
for f in sys.argv[1:]:
    for l in open(f):
        p = l.rstrip('\n').split('\t')
        if len(p) == 2 and p[1] in ('A', 'B', 'C', 'D'): A[p[0]] = p[1]
AI = json.load(open(AJ)) if os.path.exists(AJ) else {}
cnt = collections.Counter()
for f in glob.glob(DS + 'exams/*/*/questions/*.json'):
    Q = json.load(open(f)); ch = False
    for q in Q:
        a = A.get(q['id'])
        if not a: continue
        if q.get('answer') or a not in q['options']: cnt['skipped'] += 1; continue
        q['answer'] = a; q['answer_source'] = 'ai_answer'; ch = True; cnt['merged'] += 1
        AI.setdefault(f"{q['exam']}/{q['cycle']}/{q['paper']}", {'src': 'ai_answer', 'a': {}})['a'][str(q['q_no'])] = a
    if ch: json.dump(Q, open(f, 'w'), ensure_ascii=False, indent=1)
json.dump(AI, open(AJ, 'w'))
print(dict(cnt), 'answers read', len(A))
