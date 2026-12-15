"""Put the AxomRank mark on the exam PDFs: a light Rang Ghar and name in the middle of each page and a tiny
footer with the site address. Run it after strip_watermarks.py, on PDFs that do not have the mark yet.

The footer says "study copy", because the papers belong to the bodies that set them, not to AxomRank. It goes where
the bottom margin is empty; when there is no empty spot the page is made slightly taller instead, so nothing is covered.
usage: python pipeline/scripts/brand_pdfs.py <output-dir>    (reads dataset/, never overwrites it)"""
import glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
F = '/usr/share/fonts/truetype/noto/NotoSans-'; MAROON = (.502, .082, .102)
TEXT = 'Study copy from AxomRank  ·  pyq.axomrank.com'; URL = 'https://pyq.axomrank.com/'; MARK = 'AxomRank-mark-v1'
OPACITY = .075

def font(name, text):
    '''only the letters used, so the mark adds a few KB per file'''
    import io
    from fontTools import subset, ttLib
    t = ttLib.TTFont(F + name); u = subset.Subsetter(subset.Options(layout_features=[], hinting=False)); u.populate(text=text); u.subset(t)
    b = io.BytesIO(); t.save(b); return pymupdf.Font(fontbuffer=b.getvalue())
bold, reg = font('Bold.ttf', 'AxomRank'), font('Regular.ttf', TEXT)

def centre():
    '''200 x 160 pt vector mark'''
    svg = open(B + 'site/assets/rang-ghar-maroon.svg').read().replace('<path ', f'<path fill-opacity="{OPACITY}" ')
    logo = pymupdf.open('pdf', pymupdf.open(stream=svg.encode(), filetype='svg').convert_to_pdf())
    d = pymupdf.open(); p = d.new_page(width=200, height=160); h = 170 * logo[0].rect.height / logo[0].rect.width
    p.show_pdf_page(pymupdf.Rect(15, 5, 185, 5 + h), logo, 0)
    w = pymupdf.TextWriter(p.rect); s = 170 / bold.text_length('AxomRank', 1); w.append((15, 5 + h + s * .95), 'AxomRank', font=bold, fontsize=s)
    w.write_text(p, color=MAROON, opacity=OPACITY); return d

def footer():
    s = 10; w = reg.text_length(TEXT, s) + 8; d = pymupdf.open(); p = d.new_page(width=w, height=14)
    t = pymupdf.TextWriter(p.rect); t.append((4, 10.3), TEXT, font=reg, fontsize=s); t.write_text(p, color=MAROON, opacity=.8); return d

def ink(p, r):
    '''share of the area that is not plain background'''
    x = p.get_pixmap(dpi=100, clip=r, colorspace=pymupdf.csGRAY, alpha=False); v = np.frombuffer(x.samples, np.uint8)
    return 1. if not v.size else float((v < np.median(v) - 28).mean()) + (1 if np.median(v) < 120 else 0)

def box(d, p):
    '''visible box in PDF coordinates (CropBox within MediaBox, either may be inherited)'''
    def get(k):
        x = p.xref
        while x:
            t, v = d.xref_get_key(x, k)
            if t == 'xref': v = d.xref_object(int(v.split()[0])); t = 'array'
            if t == 'array': a = [float(n) for n in v.strip('[] ').split()]; return [min(a[0], a[2]), min(a[1], a[3]), max(a[0], a[2]), max(a[1], a[3])]
            t, v = d.xref_get_key(x, 'Parent'); x = int(v.split()[0]) if t == 'xref' else 0
    m = get('MediaBox'); c = get('CropBox') or m
    return max(m[0], c[0]), max(m[1], c[1]), min(m[2], c[2]), min(m[3], c[3])

def brand(a):
    f, o = a; d = pymupdf.open(f)
    if MARK in (d.metadata.get('keywords') or ''): return None
    C, T = centre(), footer(); tall = 0
    for p in d:
        if not p.is_wrapped: p.wrap_contents()
        W, H = p.rect.width, p.rect.height; m = min(W, H); fw = min(.36 * W, .42 * m); fh = fw * T[0].rect.height / T[0].rect.width; y = H - fh - .006 * H
        spots = [pymupdf.Rect(x, y, x + fw, y + fh) for x in ((W - fw) / 2, .03 * W, W - fw - .03 * W)]
        score = [ink(p, r) for r in spots]; k = next((i for i, s in enumerate(score) if s < .004), None)
        cw = .56 * m; ch = cw * .8; mid = pymupdf.Rect((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)
        rot = p.rotation; U = lambda r: r * p.derotation_matrix
        if k is None:                                      # no empty spot: add a thin strip under the page
            tall += 1; add = fh * 1.3; x0, y0, x1, y1 = box(d, p)
            if rot == 0: y0 -= add
            elif rot == 90: x1 += add
            elif rot == 180: y1 += add
            else: x0 -= add
            for key in ('MediaBox', 'CropBox'): d.xref_set_key(p.xref, key, f'[{x0:.3f} {y0:.3f} {x1:.3f} {y1:.3f}]')
            for key in ('TrimBox', 'BleedBox', 'ArtBox'): d.xref_set_key(p.xref, key, 'null')
            p = d.reload_page(p); assert abs(p.rect.height - H - add) < 1 and abs(p.rect.width - W) < 1, (f, p.number, p.rect, W, H)
            r = pymupdf.Rect((W - fw) / 2, H + fh * .15, (W + fw) / 2, H + fh * 1.15)
        else: r = spots[k]
        p.show_pdf_page(mid * p.derotation_matrix, C, 0, rotate=rot); p.show_pdf_page(r * p.derotation_matrix, T, 0, rotate=rot)
        p.insert_link({'kind': pymupdf.LINK_URI, 'from': r * p.derotation_matrix, 'uri': URL})
    M = d.metadata; M['keywords'] = ', '.join(x for x in (M.get('keywords'), MARK) if x); d.set_metadata(M)
    g = os.path.join(o, f[len(B):]); os.makedirs(os.path.dirname(g), exist_ok=True); d.save(g, garbage=0 if d.is_repaired else 3, deflate=True)   # damaged file: leave its objects alone
    return dict(file=f[len(B):], pages=len(d), taller=tall, bytes=[os.path.getsize(f), os.path.getsize(g)])

if __name__ == '__main__':
    fs = sys.argv[2:] or sorted(glob.glob(B + 'dataset/exams/*/*/papers/*.pdf') + glob.glob(B + 'dataset/exams/*/*/answer_keys/*.pdf'))
    with ProcessPoolExecutor() as ex: L = [r for r in ex.map(brand, [(os.path.abspath(f), sys.argv[1]) for f in fs]) if r]
    json.dump(L, open(os.path.join(sys.argv[1], 'log.json'), 'w'), indent=1)
    print(len(L), 'files,', sum(r['pages'] for r in L), 'pages,', sum(r['taller'] for r in L), 'made taller,', *(round(sum(r['bytes'][i] for r in L) / 1e6) for i in (0, 1)), 'MB')
