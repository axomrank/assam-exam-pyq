import json,re,hashlib,collections,glob
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; P=json.load(open(B+'pipeline/plan.json')); st=collections.Counter()
for o in P:
    if 'code' not in o or not o.get('scan') or not o['exam'].startswith('APSC'): continue
    h=hashlib.sha256(open(B+o['src'],'rb').read()).hexdigest()[:16]; c=collections.Counter(); F=sorted(glob.glob(f'{B}ocr-tools/cache/{h}/p*.json'))
    for f in F:
        j=json.load(open(f)); H=j.get('h',1); pg=set()
        for l in j['lines']:
            if l[1]>.88*H or l[3]<.08*H:
                for m in re.finditer(r'\d{1,3}\s*[-–—]\s*([A-D])(?![A-Za-z])|/\s*([A-D])\s*$',l[4].strip()): pg.add(m[1] or m[2])
        for x in pg: c[x]+=1
    if c:
        (x,n),*r=c.most_common(); s=x if n>=max(4,.25*len(F)) and (not r or r[0][1]<.25*n) else None
    else: s=None
    if s and o['series'] and s!=o['series']: st['conflict']+=1; print('CONFLICT',o['exam'],o['code'],'cover',o['series'],'footer',dict(c))
    elif s and o['series']: st['confirmed']+=1
    elif s: st['new']+=1; o['series']=s
    else: st['cover only' if o['series'] else 'unknown']+=1
    if s and o['series']!=s: o['series']=s
json.dump(P,open(B+'pipeline/plan.json','w'),indent=0); print(dict(st))
