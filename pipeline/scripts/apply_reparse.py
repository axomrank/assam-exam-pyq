"""Merge the geometry re-parse into dataset/exams/*/*/questions/*.json.

Per question: the re-parse wins when it found four clean options; otherwise the old
text is kept if it had four options; otherwise the re-parse text with an image.
Answers: old record by question number, else the official key (pipeline/keys.json).
Images are kept only where text cannot carry the question (figure words, low OCR
confidence, lost maths/symbols, options not recovered). Text-layer papers from the
repo keep their text; match lists / grid options there are rewritten as pairs and
their table-only images dropped.

usage: .venv/bin/python apply_reparse.py [--new]   (--new also builds papers listed in NEW)"""
import json, re, os, sys, glob, shutil, collections
sys.path.insert(0, os.path.dirname(__file__))
import reparse_ocr as R
B = R.B; DS = R.DS; TRASH = B + '.reparse_backup/'
KEYS = json.load(open(B + 'pipeline/keys.json'))
PLAN = {(o['exam'], str(o['cycle']), o['code']): o for o in json.load(open(B + 'pipeline/plan.json')) if 'code' in o}
REPO = B
TRANS = B + 'pipeline/transcribed/'  # papers read from page images by a model (text_source 'transcribed')
NEW = {  # exam/cycle/code: (title, note, answer key file or None, key type)
    'HS-TET/2021/Paper-II-OptionB-Science': ('Paper II Option B (Science)', '', None),  # built with assam-exam-pyq/scripts/extract.py (text layer)
    'Secondary-TET/2013/English-Part-2': ('English Part 2', 'Only the English part of the paper is available.', None),
    'DHS-Grade-IV/2019/Paper-SetA': ('Grade IV (Ward Boy, Chowkidar, Peon)', '', None),
    'DHSFW/2019/Field-Social-Worker': ('Field Worker and Social Worker', '', None),
    'PNRD/2018/Paper-2-SeriesA': ('Paper 2 (Series A)', '', None),
    'PNRD/2018/Paper-Group-A': ('Paper (Group A)', '', None),
    'DElEd-PET/2022/PET-2022': ('PET 2022', 'Memory-based copy, not the official paper.', None),
    'DElEd-PET/2024/PET-2024': ('PET 2024', 'Third-party copy.', None),
    'DElEd-PET/2025/PET-2025': ('PET 2025', '', None),
}
BADT = re.compile(r'[$\\{}∞]|[^\x00-\x7f–—‘’“”₹°²³½¼¾×÷±·•…αβγδθλμπσωΩΔ√≤≥≠→éèā₀-₉⁰-⁹⁻⁺ঀ-৿À-ÿ]')
def flag(q):
    s = q['question'] + ' ' + ' '.join(q['options'].values()); f = []
    if len(q['options']) < 4 or not all(q['options'].values()): f.append('options_incomplete')
    if len(set(q['options'].values())) < len(q['options']): f.append('options_repeat')
    if BADT.search(s): f.append('symbols')
    if any(len(v) > 180 for v in q['options'].values()) or len(q['question']) > 1800: f.append('possibly_merged')
    if len(q['question']) < 12: f.append('question_short')
    if re.search(r'(?i)given figure|following figure|diagram|figure below|shown below|the graph|the chart|adjoining', s): f.append('layout')
    if re.search(r'(?<![a-z])(\d+ ?[-–+=/] ?\d+ ?){3,}|[=√∫Σ∑]', s): f.append('math')
    return f

def key_for(e, c, p, old):
    o = PLAN.get((e, c, p)); k = KEYS.get(f'{e}/{c}/{p}', {})
    ser = o.get('series') if o else None; S = k.get('series', {})
    if ser in S:
        src = 'official_final_key' if any(re.search(r'(?i)final|FAns', x) for x in k.get('files', [])) else 'official_provisional_key'
        return {int(a): b for a, b in S[ser].items()}, src
    srcs = {q['answer_source'] for q in old if q.get('answer')}
    return {}, (srcs.pop() if len(srcs) == 1 else None)

def text_pairs(q):
    """Text-layer record: rebuild match list and grid options as pairs. Returns True if changed."""
    ch = False; hdr = None
    lines = q['question'].split('\n')
    if lines and R.HDR.match(lines[-1].strip()): hdr = lines[-1].strip()
    P = [R.as_pairs(re.sub(r'\s+', ' ', v), hdr) for v in q['options'].values()]
    if len(P) == 4 and all(P):
        q['options'] = dict(zip('ABCD', P)); ch = True
        if hdr: q['question'] = '\n'.join(lines[:-1])
    L = q['question'].split('\n'); idx = [i for i, l in enumerate(L) if R.LEFT_LBL.match(l)]
    if len(idx) >= 3:
        left, right = [], []; cur = None
        rx = re.compile(r'^(.*?\S)(?:\t+|\s{2,}|\s(?=\(?(?:[1-8]|[IVX]{1,4}|[ivx]{1,4}|[pqrs])\)?[.)]\s))(\(?(?:[1-8]|[IVX]{1,4}|[ivx]{1,4}|[pqrs])\)?[.)]?\s*\S.*)$')
        a, b = idx[0], idx[-1]
        for l in L[a:b + 1]:
            m = rx.match(l)
            if R.LEFT_LBL.match(l) and m: left.append([m[1].strip()]); right.append([m[2].strip()])
            elif R.LEFT_LBL.match(l): left.append([l.strip()]); right.append([])
            elif left:
                parts = re.split(r'\t+', l)
                left[-1].append(parts[0].strip()) if len(parts) > 1 or not right[-1] else right[-1].append(l.strip())
                if len(parts) > 1: right[-1].append(' '.join(parts[1:]).strip())
        if len(left) >= 3 and all(right):
            head = L[:a]; hl, hr = 'List-I', 'List-II'
            if head and '\t' in head[-1]:
                x = [t.strip() for t in head[-1].split('\t') if t.strip()]
                if len(x) == 2: hl, hr = x; head = head[:-1]
            q['question'] = '\n'.join(head + [hl + ':'] + ['  ' + R.join_lines(x) for x in left] + [hr + ':'] + ['  ' + R.join_lines(x) for x in right] + L[b + 1:])
            ch = True
    return ch

def crop(pdf, boxes, sizes, out):
    import pymupdf
    from PIL import Image
    d = pymupdf.open(pdf); files = []
    by = collections.OrderedDict()
    for pg, x0, y0, x1, y1 in boxes: by.setdefault(pg, []).append((x0, y0, x1, y1))
    for k, (pg, bb) in enumerate(by.items()):
        p = d[pg - 1]; w, h = sizes[pg]; s = p.rect.width / w
        X0 = min(b[0] for b in bb) - 25; Y0 = min(b[1] for b in bb) - 12; X1 = max(b[2] for b in bb) + 25; Y1 = max(b[3] for b in bb) + 12
        clip = pymupdf.Rect(max(0, X0 * s), max(0, Y0 * s), min(p.rect.width, X1 * s), min(p.rect.height, Y1 * s))
        px = p.get_pixmap(matrix=pymupdf.Matrix(2, 2), clip=clip, colorspace=pymupdf.csGRAY, alpha=False)
        im = Image.frombytes('L', (px.width, px.height), px.samples)
        if im.width > 900: im = im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS)
        f = out + ('' if k == 0 else f'-{k}') + '.webp'; os.makedirs(os.path.dirname(f), exist_ok=True)
        im.save(f, 'WEBP', quality=50, method=4); files.append(f)
    return files

def ocr_paper(e, c, p, pdf, old):
    r = R.parse_paper(pdf)
    if r is None: return None, {}
    Q, sizes = r
    pid = re.sub(r'[^A-Za-z0-9-]+', '-', f'{e}-{c}-{p}')
    O = {q['q_no']: q for q in old}
    keymap, ksrc = key_for(e, c, p, old)
    base = old[0] if old else {}
    out = []; st = collections.Counter()
    imgdir = f'{DS}exams/{e}/{c}/images/{pid}'
    if os.path.isdir(imgdir):  # crops are regenerated; keep the old set in trash
        os.makedirs(TRASH + f'{e}/{c}', exist_ok=True)
        if not os.path.exists(TRASH + f'{e}/{c}/{pid}'): shutil.move(imgdir, TRASH + f'{e}/{c}/{pid}')
        else: shutil.rmtree(imgdir)
    for n in sorted(set(Q) | set(O)):
        nq, oq = Q.get(n), O.get(n)
        if oq and R.INSTR.search(oq['question']) and len(R.INSTR.findall(oq['question'] + ' '.join(oq['options'].values()))) >= 2: oq = None
        if not nq and not oq: continue
        old_ok = oq and len([v for v in oq['options'].values() if v]) == 4
        if nq and nq['ok']: text, opts, how = nq['question'], nq['options'], 'new'
        elif old_ok: text, opts, how = oq['question'], dict(oq['options']), 'old'
        elif nq: text, opts, how = nq['question'], nq['options'], 'partial'
        else: text, opts, how = oq['question'], dict(oq['options']), 'old_partial'
        st[how] += 1
        rec = {
            'id': f'{e}-{c}-{p}-Q{n:03d}', 'exam': e, 'cycle': c, 'paper': p, 'q_no': n,
            'context': (oq or {}).get('context'), 'question': text, 'options': opts,
            'answer': (oq or {}).get('answer') or keymap.get(n),
            'answer_text': (oq or {}).get('answer_text'), 'answer_note': (oq or {}).get('answer_note'),
            'answer_source': None, 'has_visual': False, 'text_source': 'ocr', 'page': (nq or oq)['page'],
            'series': base.get('series'), 'subject': (oq or {}).get('subject', ''), 'topic': (oq or {}).get('topic', ''), 'subtopic': (oq or {}).get('subtopic', ''),
        }
        if how == 'old':
            q2 = dict(rec); text_pairs(q2); rec['question'], rec['options'] = q2['question'], q2['options']
        if nq and nq['info'].get('answer_text') and not opts: rec['answer_text'] = nq['info']['answer_text']
        if rec['answer']: rec['answer_source'] = (oq or {}).get('answer_source') or ksrc
        if nq and nq['info'].get('match'): rec['match'] = True
        mbad = (how == 'new' and 'match_ok' in nq['info'] and not nq['info']['match_ok']) or R.suspicious(text, opts)
        f = flag(rec)
        vis = bool(R.VISUAL.search(text + ' ' + ' '.join(opts.values())))
        low = nq is not None and how == 'new' and (nq['cmean'] < .9 or nq['cbad'] > 0)
        allt = text + ' ' + ' '.join(opts.values())
        mathy = 'math' in f and bool(re.search(r'[√∫Σ∑]|\b[a-zA-Z]\d\b|\d\s*/\s*\d\s*[a-z]', allt))
        need = vis or low or mathy or mbad or how in ('partial', 'old_partial') or bool(set(f) & {'options_incomplete', 'options_repeat', 'possibly_merged', 'question_short'})
        rec['has_visual'] = vis
        if low: f.append('low_confidence')
        if mbad: f.append('match_unverified')
        rec['flags'] = f; rec['images'] = []
        if os.path.exists(B + 'pipeline/reocr.json'):
            from apply_reocr import override
            if override(rec): out.append(rec); st['reocr'] += 1; continue
        if need and nq:
            fs = crop(pdf, nq['boxes'], sizes, f'{imgdir}/q{n:03d}')
            rec['images'] = ['images/' + os.path.relpath(x, f'{DS}exams/{e}/{c}/images') for x in fs]
        elif need and oq and oq.get('images'):
            src = [TRASH + f'{e}/{c}/' + i[len('images/'):] for i in oq['images']]
            got = []
            for s_, i in zip(src, oq['images']):
                if os.path.exists(s_):
                    d_ = f'{DS}exams/{e}/{c}/' + i; os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy2(s_, d_); got.append(i)
            rec['images'] = got
        st['img'] += bool(rec['images'])
        rec['in_site'] = (len(opts) == 4 and all(opts.values()) and len(set(opts.values())) == 4) or bool(rec['images']) or (not opts and bool(rec.get('answer_text')))
        out.append(rec)
    return out, st

def text_paper(old):
    st = collections.Counter()
    repo = {}
    for f in glob.glob(f"{REPO}exams/{old[0]['exam']}/{old[0]['cycle']}/data/{old[0]['paper']}.json"):
        repo = {q['q_no']: q for q in json.load(open(f))}
    for q in old:
        ch = text_pairs(q)
        vt = set(repo.get(q['q_no'], {}).get('visual_types', []))
        full = len(q['options']) == 4 and all(q['options'].values())
        if q.get('images') and full and vt and vt <= {'table_layout', 'text_mentions_visual'}:
            q['images'] = []; q['has_visual'] = False; st['img_dropped'] += 1
        st['pairs'] += ch
    return old, st

if __name__ == '__main__':
    T = collections.Counter(); log = []
    files = sorted(glob.glob(DS + 'exams/*/*/questions/*.json'))
    todo = [(f, json.load(open(f))) for f in files]
    if '--new' in sys.argv:
        SKIP = set(json.load(open(B + 'pipeline/pdf_only.json')))  # written-answer papers: PDF kept for download, no question records
        for k in NEW:
            if k in SKIP: continue
            e, c, p = k.split('/'); f = f'{DS}exams/{e}/{c}/questions/{p}.json'
            if f not in files: todo.append((f, []))
    for f, old in todo:
        e, c = f.split('/')[-4:-2]; p = os.path.basename(f)[:-5]
        if old and old[0]['text_source'] not in ('ocr',):
            if old[0]['text_source'] != 'pdf_text':
                for r in old: text_pairs(r)
                json.dump(old, open(f, 'w'), ensure_ascii=False, indent=1)
            if old[0]['text_source'] == 'pdf_text':
                recs, st = text_paper(old)
                json.dump(recs, open(f, 'w'), ensure_ascii=False, indent=1); T.update(st)
            continue
        tf = f'{TRANS}{e}__{c}__{p}.json'
        if os.path.exists(tf):
            recs = []
            for t in json.load(open(tf)):
                o = {k: v for k, v in (t.get('options') or {}).items() if k in 'ABCD'}
                rec = dict(id=f"{e}-{c}-{p}-Q{t['q_no']:03d}", exam=e, cycle=c, paper=p, q_no=t['q_no'], context=None, question=t['question'], options=o,
                           answer=t.get('answer') if t.get('answer') in o else None, answer_text=t.get('answer_text'), answer_note=None, answer_source=None,
                           has_visual=bool(t.get('figure')), text_source='transcribed', page=None, series=None, subject='', topic='', subtopic='')
                if rec['answer'] or rec['answer_text']: rec['answer_source'] = 'printed_in_copy'
                rec['flags'] = flag(rec) if o else []
                rec['images'] = []
                rec['in_site'] = not rec['has_visual'] and ((len(o) == 4 and all(o.values())) or (not o and bool(rec['answer_text'])))
                text_pairs(rec); recs.append(rec)
            seen = set(); recs = [r for r in recs if not (r['id'] in seen or seen.add(r['id']))]
            os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(recs, open(f, 'w'), ensure_ascii=False, indent=1); log.append((f'{e}/{c}/{p}', 'transcribed', len(recs))); continue
        pdf = glob.glob(f'{DS}exams/{e}/{c}/papers/{p}.pdf')
        if not pdf: log.append(('nopdf', e, c, p)); continue
        recs, st = ocr_paper(e, c, p, pdf[0], old)
        if recs is None: log.append(('nocache', e, c, p)); continue
        if not old:
            for r in recs: r['series'] = None
        for r in recs: text_pairs(r)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        json.dump(recs, open(f, 'w'), ensure_ascii=False, indent=1); T.update(st)
        log.append((f'{e}/{c}/{p}', len(old), len(recs), dict(st)))
    json.dump(log, open(B + 'pipeline/reparse_log.json', 'w'), indent=0)
    print(dict(T)); print([l for l in log if l[0] in ('nopdf', 'nocache')])
