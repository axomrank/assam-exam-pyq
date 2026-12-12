"""Rebuild dataset/questions.csv, dataset/catalog.csv and site/practice/data + site/practice/img from
dataset/exams/*/*/questions/*.json (the canonical records).
usage: .venv/bin/python rebuild.py"""
import json, re, os, csv, glob, shutil, collections, sys
sys.path.insert(0, os.path.dirname(__file__))
B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; DS = B + 'dataset/'; ST = B + 'site/practice/'
from apply_reparse import NEW
OLDCAT = {p['id']: p for p in json.loads(re.sub(r'^window.PYQ_CATALOG=|;\s*$', '', open(ST + 'data/catalog.js').read()))}
OLDPUB = {(r['exam'], r['cycle'], r['paper']): r for r in csv.DictReader(open(DS + 'catalog.csv'))}
TOP = ['ADRE', 'APSC-CCE-Prelims', 'Assam-Police-SI', 'Assam-Police-Constable', 'Assam-Police-Written-Test', 'TET', 'HS-TET', 'TET-cum-Recruitment', 'Secondary-TET',
       'Gauhati-High-Court-JAA', 'Secretariat-JAA', 'PNRD', 'DHS-Grade-III', 'DHS-Grade-IV', 'DHSFW', 'DME', 'Forest-Guard', 'Dibrugarh-University-BEd-CET', 'Gauhati-University-BEd-CET', 'DElEd-PET', 'APDCL-AAO']
rank = lambda e: TOP.index(e) if e in TOP else 50
SRC = {'official_final_key': 'official final key', 'official_provisional_key': 'official provisional key', 'worked_solution': 'worked solution, not an official key',
       'editorial_solution': 'edited practice question, not official', 'third_party_memory_based': 'memory-based, unofficial', 'printed_in_copy': 'answer printed in the third-party copy, not an official key', 'ai_answer': 'answered by Claude from general knowledge, not an official key'}
# superseded partial copies: the fuller new paper replaces them on the site
SUPERSEDED = {}

def main():
    if os.path.isdir(ST + 'img'):
        os.makedirs(B + '.reparse_backup', exist_ok=True)
        if not os.path.exists(B + '.reparse_backup/site-img'): shutil.move(ST + 'img', B + '.reparse_backup/site-img')
        else: shutil.rmtree(ST + 'img')
    if os.path.isdir(ST + 'data/papers'):
        if not os.path.exists(B + '.reparse_backup/site-papers'): shutil.move(ST + 'data/papers', B + '.reparse_backup/site-papers')
        else: shutil.rmtree(ST + 'data/papers')
    os.makedirs(ST + 'data/papers', exist_ok=True)
    ALL = []; CAT = []; PUB = []; nimg = 0
    for f in sorted(glob.glob(DS + 'exams/*/*/questions/*.json')):
        e, c = f.split('/')[-4:-2]; code = os.path.basename(f)[:-5]
        qs = json.load(open(f))
        if not qs: continue
        pid = re.sub(r'[^A-Za-z0-9-]+', '-', f'{e}-{c}-{code}')
        old = OLDCAT.get(pid, {}); op = OLDPUB.get((e, c, code), {})
        nw = NEW.get(f'{e}/{c}/{code}')
        title = old.get('title') or op.get('title') or (nw[0] if nw else code.replace('-', ' '))
        site = []
        for q in qs:
            ALL.append(q)
            if not q.get('in_site'): continue
            s = {'k': str(q['q_no']), 'n': q['q_no'], 'q': q['question']}
            if q['options']: s['o'] = q['options']
            if q.get('answer'): s['a'] = q['answer']
            if q.get('answer_text') and not q.get('answer'): s['t'] = q['answer_text']
            if q.get('context'): s['c'] = q['context']
            if q.get('images'):
                s['g'] = []
                for i in q['images']:
                    rel = i[len('images/'):]; src = f'{DS}exams/{e}/{c}/{i}'; dst = f'{ST}img/{rel}'
                    if not os.path.exists(src): continue
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if not os.path.exists(dst):
                        try: os.link(src, dst)
                        except OSError: shutil.copy2(src, dst)
                    s['g'].append('img/' + rel); nimg += 1
                if not s['g']: del s['g']
            fl = set(q.get('flags') or [])
            if q['text_source'] in ('ocr', 'transcribed') and fl - {'layout', 'math', 'symbols'}: s['r'] = 1
            if q.get('answer_note') and q.get('answer_source') in ('worked_solution', 'editorial_solution'): s['x'] = q['answer_note']
            if SRC.get(q.get('answer_source')): s['s'] = SRC[q['answer_source']]
            site.append(s)
        seen = set()
        for i, s in enumerate(site):
            if s['k'] in seen: s['k'] += f'x{i}'
            seen.add(s['k'])
        ans = sum('a' in s for s in site)
        srcs = {q.get('answer_source') for q in qs if q.get('answer')}
        lab = {s.get('s') for s in site if 'a' in s}; off = any(x and x.startswith('official') for x in lab); ai = SRC['ai_answer'] in lab
        if ai or not old.get('key'):
            key = 'official' if off and not ai and len(lab) <= 2 else 'mixed' if off and ai else 'ai' if ai and len(lab) == 1 else ('mixed' if ai else (old.get('key') or ('official' if off else 'unofficial' if lab else 'none')))
        else: key = old['key']
        scan = qs[0]['text_source'] in ('ocr', 'transcribed')
        note = old.get('note')
        if note is not None and ans and 'No official key matched' in note and ai: note = re.sub(r'\s*No official key matched, so answers are not shown\.', '', note).strip()
        if note is None:
            note = (nw[1] + ' ' if nw and nw[1] else '') + ('Read from a scan. Check the printed paper before relying on it.' if scan else '')
            if not ans: note += ' No official key matched, so answers are not shown.'
            note = note.strip()
        live = len(site) >= 15 and pid not in SUPERSEDED
        if live:
            open(f'{ST}data/papers/{pid}.js', 'w').write(f'PYQ_PAPER({json.dumps(pid)},' + json.dumps({'questions': site}, ensure_ascii=False, separators=(',', ':')) + ');\n')
            CAT.append(dict(id=pid, exam=e, cycle=str(c), title=title, n=len(site), answered=ans, key=key, note=note, rank=rank(e)))
        PUB.append(dict(exam=e, cycle=c, paper=code, questions=len(qs), usable=sum(bool(q.get('in_site')) for q in qs), answered=sum(bool(q.get('answer')) for q in qs),
                        official=sum((q.get('answer_source') or '').startswith('official') for q in qs), ai=sum(q.get('answer_source') == 'ai_answer' for q in qs)))
    CAT.sort(key=lambda p: (p['rank'], p['exam'], p['cycle'], p['title']))
    open(ST + 'data/catalog.js', 'w').write('window.PYQ_CATALOG=' + json.dumps(CAT, ensure_ascii=False, separators=(',', ':')) + ';\n')
    with open(DS + 'catalog.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(PUB[0].keys())); w.writeheader(); w.writerows(PUB)
    F = ['id', 'exam', 'cycle', 'paper', 'q_no', 'context', 'question', 'option_a', 'option_b', 'option_c', 'option_d', 'answer', 'answer_text', 'answer_source', 'text_source', 'has_visual', 'images', 'page', 'subject', 'topic', 'subtopic', 'flags', 'in_site']
    with open(DS + 'questions.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(F)
        for r in ALL:
            w.writerow([r['id'], r['exam'], r['cycle'], r['paper'], r['q_no'], r.get('context'), r['question'], *[r['options'].get(x, '') for x in 'ABCD'], r.get('answer'), r.get('answer_text'),
                        r.get('answer_source'), r['text_source'], int(bool(r.get('has_visual'))), '|'.join(r.get('images') or []), r.get('page'), r.get('subject', ''), r.get('topic', ''), r.get('subtopic', ''),
                        '|'.join(r.get('flags') or []), int(bool(r.get('in_site')))])
    ids = collections.Counter(r['id'] for r in ALL)
    print('records', len(ALL), 'dup ids', sum(v > 1 for v in ids.values()), 'papers', len(PUB), 'in site', len(CAT), 'site questions', sum(p['n'] for p in CAT),
          'answered', sum(p['answered'] for p in CAT), 'with image', sum(bool(r.get('images')) for r in ALL), 'site images', nimg)

if __name__ == '__main__': main()
