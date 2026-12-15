"""Lift third-party website stamps (JobAssam, GovJobAssam, Adda247, FreshersNow) and scanner-app
footers off the exam PDFs. The stamps are separate objects drawn over the page, so only those objects
are emptied: the scan or text underneath is not re-encoded, and page counts stay the same.

Full-page adverts are deleted; the script then shifts `page` in the questions JSON and the page marks in
text/*.md (--refs). Official seals, headers, QR codes and signatures are never touched. Papers typed up by a
site (TYPED_BY) lose the visible branding too, so that credit is kept in dataset/stamps-removed.csv.
usage: python pipeline/scripts/strip_watermarks.py <output-dir>    (reads dataset/, never overwrites it)"""
import glob, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
TYPED_BY = {'DElEd-PET/': 'AglaSem (aglasem.com)', 'SI-2020-11-22-memory-based': 'Adda247 (memory-based)',
            'Secondary-TET/2013/papers/English-Part-2': 'YouTube channel, waytosuccess60'}
ADDA = {(834, 719), (2022, 423), (464, 137), (1600, 334), (375, 136), (512, 245), (1250, 463), (500, 185)}  # form sizes
JOBASSAM = {(473, 91), (1004, 192)}                       # stamp image inside a form
SCANNER = {(297, 34), (467, 59), (1291, 145)}                          # CamScanner / OKEN footer images
TEXT = re.compile(r'govjobassam|scanned (by|with) (camscanner|oken)', re.I)
LINK = re.compile(r'adda247|freshersnow|jobassam|aglasem', re.I)

SITE = re.compile(r'aglasem\.com|^notes\s+·\s+sample papers|please subscribe|our whatsapp|number-\d{10}|for any query|@gmail\.com', re.I)
TILT = re.compile(rb'BT(?:(?!ET\b).)*?\b(-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) Tm(?:(?!\bET\b).)*?\bET', re.S)

def advert(p):
    x = p.get_pixmap(dpi=20); n = x.n; s = x.samples; px = x.width * x.height
    return sum(max(s[i:i + 3]) - min(s[i:i + 3]) > 90 for i in range(0, px * n, n)) / px > .45 or 'THANKS FOR WATCHING' in p.get_text()

def typed(d, f, log):
    '''visible branding of the papers a site typed up'''
    import io, numpy as np
    from PIL import Image
    for n, p in enumerate(d):
        if f.endswith('PET-2022.pdf'):                    # page is one picture; the orange mark is invisible in its red channel
            i = p.get_images()[0]; v = np.array(Image.open(io.BytesIO(d.extract_image(i[0])['image'])).convert('RGB')).astype(int)
            warm = (v[..., 0] - v[..., 2] > 6) & (v[..., 0] >= v[..., 1]); v[warm] = v[warm][:, :1]
            v[v.min(2) > 215] = 255                       # faint leftover of the mark on white paper
            if n == 0: v[int(.455 * v.shape[0]):int(.685 * v.shape[0])] = 255     # cover drawing carrying the logo
            b = io.BytesIO(); Image.fromarray(v.astype('uint8')).save(b, 'PNG'); p.replace_image(i[0], stream=b.getvalue()); log['text'] += 1; continue
        if 'DElEd-PET/' in f:
            c = p.read_contents(); k = TILT.sub(lambda m: m[0] if abs(float(m[2])) < .01 else b' ', c)
            if k != c: d.update_stream(p.get_contents()[0], k); [d.update_stream(x, b' ') for x in p.get_contents()[1:]]; log['text'] += 1
        R = [pymupdf.Rect(l['bbox']) for b in p.get_text('dict', flags=0)['blocks'] for l in b.get('lines', []) if SITE.search(''.join(s['text'] for s in l['spans']))]
        if 'English-Part-2' in f and R:
            y = min(r.y0 for r in R if r.width) ; bar = [x['rect'] for x in p.get_drawings() if x.get('fill') == (1.0, 0.0, 0.0) and x['rect'].width > 300]
            if bar: R = [pymupdf.Rect(30, bar[0].y0 - 3, p.rect.width, bar[0].y1 + 3)]
        for r in R: p.add_redact_annot(r, fill=False); log['text'] += 1
        if R: p.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE if 'English-Part-2' in f else 0, graphics=1 if 'English-Part-2' in f else 0, text=0)

def clean(a):
    f, out = a; rel = f[len(B):]
    d = pymupdf.open(f); forms = {}; log = dict(file=rel, pages=len(d), stamps=0, text=0, links=0, footers=0, adverts=[])
    for p in d:
        tagged = b'Watermark' in p.read_contents()
        for x, name, _, box in p.get_xobjects():
            size = (round(abs(box[2] - box[0])), round(abs(box[3] - box[1])))
            if name.startswith('NxFm') or (tagged and re.match(r'Fm\d+$', name) and size in ADDA): forms[x] = 1
        for i in p.get_images(full=True):
            if (i[2], i[3]) in JOBASSAM and i[9]: forms[i[9]] = 1
    for x in forms:
        if not (d.xref_stream(x) or b'').strip(): continue
        d.update_stream(x, b' '); d.xref_set_key(x, 'Resources', '<<>>'); log['stamps'] += 1
    for p in d:
        for l in p.get_links():
            if LINK.search(l.get('uri') or ''): p.delete_link(l); log['links'] += 1
        for i in p.get_images(full=True):
            if (i[2], i[3]) in SCANNER: p.delete_image(i[0]); log['footers'] += 1
        hit = [l for b in p.get_text('dict', flags=0)['blocks'] for l in b.get('lines', []) if TEXT.search(''.join(s['text'] for s in l['spans']))]
        for l in hit: p.add_redact_annot(pymupdf.Rect(l['bbox']), fill=False); log['text'] += 1
        if hit: p.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE, text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    if any(k in f for k in TYPED_BY): typed(d, f, log)
    if 'BEd-CET/2019' in f:                                # footer is part of the scan: blank that strip of the picture
        for p in d:
            i = [i for i in p.get_image_info() if i['width'] == 1449]
            if i: b = pymupdf.Rect(i[0]['bbox']); p.add_redact_annot(pymupdf.Rect(b.x0 + .55 * b.width, b.y1 - 32, b.x1, b.y1), fill=False); p.apply_redactions(images=2, graphics=0, text=1); log['footers'] += 1
    log['adverts'] = [n + 1 for n, p in enumerate(d) if advert(p)]
    if log['adverts']: d.delete_pages([n - 1 for n in log['adverts']])
    if not any(log[k] for k in ('stamps', 'text', 'links', 'footers', 'adverts')): return None
    o = os.path.join(out, rel); os.makedirs(os.path.dirname(o), exist_ok=True); d.save(o, garbage=3, deflate=True)
    log['bytes'] = [os.path.getsize(f), os.path.getsize(o)]; return log

def refs(log):
    '''move page references after advert pages were deleted'''
    for r in log:
        gone = r['adverts']; f = B + r['file']
        if not gone: continue
        new = lambda n: n - sum(g < n for g in gone)
        q = f.replace('/papers/', '/questions/')[:-4] + '.json'; t = f.replace('/papers/', '/text/') + '.md'
        if os.path.exists(q):
            raw = open(q).read(); Q = json.loads(raw)
            hit = [x['id'] for x in Q if x.get('page') in gone]; assert not hit, (q, hit)
            for x in Q:
                if x.get('page'): x['page'] = new(x['page'])
            open(q, 'w').write(json.dumps(Q, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
        if os.path.exists(t):
            P = re.split(r'(?m)^<!-- page (\d+) -->$', open(t).read()); o = P[0]
            for n, body in zip(map(int, P[1::2]), P[2::2]):
                if n not in gone: o += f'<!-- page {new(n)} -->' + body
            open(t, 'w').write(o)

if __name__ == '__main__' and sys.argv[1] == '--refs': refs(json.load(open(sys.argv[2])))
elif __name__ == '__main__':
    fs = sorted(glob.glob(B + 'dataset/exams/*/*/papers/*.pdf') + glob.glob(B + 'dataset/exams/*/*/answer_keys/*.pdf'))
    with ProcessPoolExecutor() as ex: L = [r for r in ex.map(clean, [(f, sys.argv[1]) for f in fs]) if r]
    json.dump(L, open(os.path.join(sys.argv[1], 'log.json'), 'w'), indent=1)
    for r in L: print(r)
    print(len(L), 'files cleaned')
