"""Re-OCR image-only questions at high resolution and re-parse each one on its own.
Writes pipeline/reocr.json {id: {question, options, conf}} for questions that now pass every
check (four distinct options, no merge signs, consistent match list, good OCR confidence).
apply_reparse.py uses these overrides and drops the image.
Skips maths/reasoning (by classified subject) and questions with figures.
usage: .venv/bin/python reocr.py [--limit N]"""
import json, glob, os, sys, re, collections, statistics
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import reparse_ocr as R
B = R.B; DS = R.DS; OUT = B + 'pipeline/reocr.json'
SKIP_SUBJ = {'Mathematics', 'Reasoning', 'Aptitude'}

def subjects():
    import csv
    csv.field_size_limit(10 ** 9)
    return {r['id']: r['subject'] for r in csv.DictReader(open(DS + 'analysis/classified.csv'))}

def ocr_region(job):
    pdf, items = job  # items: [(id, q_no, boxes, sizes)]
    import pymupdf, numpy as np
    from ocr_cache import engine
    d = pymupdf.open(pdf); out = {}
    for qid, n, boxes, sizes in items:
        rows = []
        by = collections.OrderedDict()
        for pg, x0, y0, x1, y1 in boxes: by.setdefault(pg, []).append((x0, y0, x1, y1))
        for k, (pg, bb) in enumerate(by.items()):
            p = d[pg - 1]; w, h = sizes[str(pg)] if str(pg) in sizes else sizes[pg]; s = p.rect.width / w
            clip = pymupdf.Rect(max(0, (min(b[0] for b in bb) - 20) * s), max(0, (min(b[1] for b in bb) - 8) * s),
                                min(p.rect.width, (max(b[2] for b in bb) + 30) * s), min(p.rect.height, (max(b[3] for b in bb) + 8) * s))
            z = 4.2
            px = p.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=clip, colorspace=pymupdf.csRGB, alpha=False)
            img = np.frombuffer(px.samples, dtype=np.uint8).reshape(px.height, px.width, 3)[:, :, ::-1].copy()
            res = engine()(img); L = []
            for b, t, sc in zip(res.boxes if res.boxes is not None else [], res.txts or [], res.scores or []):
                xs = [float(q[0]) for q in b]; ys = [float(q[1]) for q in b]
                L.append([min(xs), min(ys) + k * 100000, max(xs), max(ys) + k * 100000, t, round(float(sc), 3)])
            o = R.clean_page({'w': px.width, 'h': px.height, 'lines': L}, False)
            rows += R.group_rows(o['lines'], pg, 0)
        if not rows: continue
        H = statistics.median(r.h for r in rows)
        i0 = next((i for i, r in enumerate(rows[:4]) if R.NUM.match(r.text()) and int(R.NUM.match(r.text())[1]) == n), None)
        if i0 is None: continue
        rows = rows[i0:]
        # stop at the next question number, if the crop caught it
        for j in range(1, len(rows)):
            m = R.NUM.match(rows[j].text())
            if m and int(m[1]) == n + 1 and rows[j].x0 <= rows[0].x0 + H: rows = rows[:j]; break
        rows[0] = R._R(rows[0], R.NUM.match(rows[0].text())[2])
        stem, O, ok, info = R.parse_block(rows, H)
        allb = [b for r in rows for b in r.segs]
        cmean = sum(b[5] * len(b[4]) for b in allb) / max(1, sum(len(b[4]) for b in allb))
        if not ok or R.suspicious(stem, O) or cmean < .9 or not R.labels_present(stem, O): continue
        if (info.get('match') or info.get('grid') or re.search(r'(?i)\bmatch\b', stem)) and not R.match_valid(stem, O): continue
        if any(len(v) > 160 for v in O.values()) or len(stem) < 10: continue
        out[qid] = {'question': stem, 'options': O, 'conf': round(cmean, 3)}
    return out

if __name__ == '__main__':
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    IDS = set(open(sys.argv[sys.argv.index('--ids') + 1]).read().split()) if '--ids' in sys.argv else None
    SUB = subjects(); jobs = collections.defaultdict(list); n = 0
    for f in sorted(glob.glob(DS + 'exams/*/*/questions/*.json')):
        Q = [q for q in json.load(open(f)) if q['images'] and q['text_source'] == 'ocr' and not q['has_visual'] and (SUB.get(q['id']) not in SKIP_SUBJ or IDS is not None)]
        if not Q: continue
        e, c = f.split('/')[-4:-2]; p = os.path.basename(f)[:-5]; pdf = f'{DS}exams/{e}/{c}/papers/{p}.pdf'
        r = R.parse_paper(pdf)
        if not r: continue
        P, sizes = r
        for q in Q:
            if IDS is not None and q['id'] not in IDS: continue
            if q['q_no'] in P and (lim is None or n < lim):
                bx = list(P[q['q_no']]['boxes'])
                if IDS is not None:  # extend the last column segment down to the next question (option rows OCR lost)
                    pg, x0, y0, x1, y1 = bx[-1]; hh = statistics.median(b[4] - b[2] for b in bx) or 30
                    nx = P.get(q['q_no'] + 1)
                    nb = nx['boxes'][0] if nx else None
                    y2 = nb[2] - 4 if nb and nb[0] == pg and nb[2] > y1 and abs(nb[1] - x0) < 6 * hh else y1 + 9 * hh
                    w, h = sizes[pg]
                    bx.append((pg, x0, y1, max(x1, x0 + .3 * w), min(h, y2)))
                jobs[pdf].append((q['id'], q['q_no'], bx, sizes)); n += 1
    print('questions', n, 'papers', len(jobs), flush=True)
    res = {}
    with ProcessPoolExecutor(6) as ex:
        for i, o in enumerate(ex.map(ocr_region, jobs.items()), 1):
            res.update(o)
            if i % 10 == 0: print(i, len(jobs), 'recovered', len(res), flush=True)
    old = json.load(open(OUT)) if os.path.exists(OUT) and (lim is None or IDS is not None) else {}
    old.update(res); json.dump(old, open(OUT, 'w'), ensure_ascii=False, indent=0)
    print('recovered', len(res), 'of', n)
