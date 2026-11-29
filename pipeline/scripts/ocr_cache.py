"""Build the line-geometry cache (pipeline/ocr_cache/<sha16>/pNNN.json) for papers.
Pages with a clean English text layer use it; other pages are read with RapidOCR.
usage: .venv/bin/python ocr_cache.py PDF [PDF ...]   (also DME 2025 / CCE papers missing a cache)"""
import json, os, sys, re, hashlib
from concurrent.futures import ProcessPoolExecutor
B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; C = B + 'pipeline/ocr_cache/'
_e = None
def engine():
    global _e
    if _e is None:
        from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR
        _e = RapidOCR(params={"Rec.lang_type": LangRec.EN, "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.MOBILE,
                              "Global.log_level": "error", "EngineConfig.onnxruntime.intra_op_num_threads": 2, "EngineConfig.onnxruntime.inter_op_num_threads": 1})
    return _e
def clean_text(t):
    w = re.findall(r'[A-Za-z]{2,}', t)
    if len(w) < 40: return False
    common = sum(x.lower() in ('the', 'of', 'is', 'in', 'and', 'to', 'which', 'following', 'a', 'an', 'for', 'with') for x in w)
    return common / len(w) > .06
def page(a):
    src, i, cf = a
    if os.path.exists(cf): return 'cached'
    import pymupdf, numpy as np
    d = pymupdf.open(src); p = d[i]; r = p.rect
    if clean_text(p.get_text()):
        z = 200 / 72; L = []
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                for s in l['spans']:
                    t = s['text'].strip()
                    if t: x0, y0, x1, y1 = s['bbox']; L.append([x0 * z, y0 * z, x1 * z, y1 * z, t, 1.0])
        # merge spans on one line that touch
        L.sort(key=lambda l: (round((l[1] + l[3]) / 2 / 6), l[0])); M = []
        for l in L:
            if M and abs((M[-1][1] + M[-1][3]) / 2 - (l[1] + l[3]) / 2) < 6 and 0 <= l[0] - M[-1][2] < 12:
                M[-1] = [M[-1][0], min(M[-1][1], l[1]), l[2], max(M[-1][3], l[3]), M[-1][4] + ' ' + l[4], 1.0]
            else: M.append(l)
        out = {'w': r.width * z, 'h': r.height * z, 'lines': M, 'src': 'text'}
    else:
        z = min(200 / 72, 2600 / max(r.width, r.height)); z = max(z, 1600 / max(r.width, r.height))
        px = p.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace=pymupdf.csRGB, alpha=False)
        img = np.frombuffer(px.samples, dtype=np.uint8).reshape(px.height, px.width, 3)[:, :, ::-1].copy()
        res = engine()(img); L = []
        for b, t, s in zip(res.boxes if res.boxes is not None else [], res.txts or [], res.scores or []):
            xs = [float(q[0]) for q in b]; ys = [float(q[1]) for q in b]; L.append([min(xs), min(ys), max(xs), max(ys), t, round(float(s), 3)])
        out = {'w': px.width, 'h': px.height, 'lines': L, 'src': 'ocr'}
    os.makedirs(os.path.dirname(cf), exist_ok=True); json.dump(out, open(cf + '.tmp', 'w'), ensure_ascii=False); os.replace(cf + '.tmp', cf)
    return out['src']
if __name__ == '__main__':
    import pymupdf
    jobs = []
    for s in sys.argv[1:]:
        h = hashlib.sha256(open(s, 'rb').read()).hexdigest()[:16]
        jobs += [(s, i, f'{C}{h}/p{i + 1:03d}.json') for i in range(len(pymupdf.open(s)))]
    with ProcessPoolExecutor(6) as ex:
        r = list(ex.map(page, jobs))
    import collections; print(len(jobs), 'pages', collections.Counter(r))
