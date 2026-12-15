"""Shared look of every AxomRank book PDF: cover and back cover with the gold insignia, page mark, and the footer that
points to the mock, pyq and download sites. Used by render_pdfs.py here and by the ebooks builder next door."""
import html, io, re
from pathlib import Path
A = Path(__file__).resolve().parents[2] / 'site/assets'
e = lambda s: html.escape(str(s or ''))
SITES = [('Free mock tests', 'mock.axomrank.com'), ('Past questions by topic', 'pyq.axomrank.com'), ('Free papers and books', 'download.axomrank.com')]
MARK = 'AxomRank-book-v1'

def svg(name): return re.sub(r'<title>.*?</title>', '', re.search(r'<svg.*</svg>', (A / name).read_text(), re.S).group(0), flags=re.S)
def insignia(cls):
    """the gold emblem with a light-to-deep gold sweep"""
    g = '<defs><linearGradient id="au" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6E3A1"/><stop offset=".42" stop-color="#D9B544"/><stop offset=".7" stop-color="#CFAA2F"/><stop offset="1" stop-color="#A77B37"/></linearGradient></defs>'
    s = svg('insignia-gold.svg').replace('#CFAA2F', 'url(#au)'); i = s.index('>') + 1
    return f'<div class="{cls}">' + s[:i] + g + s[i:] + '</div>'
def rays():
    """thin gold rays and rings behind the emblem"""
    from math import cos, sin, pi
    L = ''.join(f'<line x1="{300+r0*cos(a):.1f}" y1="{300+r0*sin(a):.1f}" x2="{300+r1*cos(a):.1f}" y2="{300+r1*sin(a):.1f}"/>' for k in range(120) for a in [k*pi/60] for r0, r1 in [(236, 290 if k % 2 else 268)])
    return f'<svg class="rays" viewBox="0 0 600 600" fill="none" stroke="#E7C873" stroke-width="1">{L}<circle cx="300" cy="300" r="228"/><circle cx="300" cy="300" r="222" stroke-width=".5"/></svg>'

CSS = '''@page axcover{margin:0}
.axc{page:axcover;position:relative;overflow:hidden;width:210mm;height:296.8mm;box-sizing:border-box;background:radial-gradient(circle at 50% 35%,#A3262B 0,#80151A 42%,#4E0A0E 100%);color:#F7F2EC;font-family:"Noto Sans","Noto Sans Bengali",sans-serif;text-align:center;break-after:page;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.axc *{box-sizing:border-box;margin:0}
.axc .fr{position:absolute;inset:8mm;border:.6mm solid #CFAA2F}.axc .fr::after{content:"";position:absolute;inset:1.4mm;border:.2mm solid #E7C873;opacity:.7}
.axc .wmk{position:absolute;top:19mm;left:0;right:0}.axc .wmk svg{height:9mm;width:53mm}
.axc .rays{position:absolute;left:50%;top:31mm;width:146mm;height:146mm;margin-left:-73mm;opacity:.55}
.axc .em{position:absolute;left:50%;top:70.5mm;width:97mm;margin-left:-48.5mm}.axc .em svg,.axc .em2 svg{width:100%;height:auto;display:block}
.axc .tt{position:absolute;left:18mm;right:18mm;top:177mm}
.axc .k{font-weight:700;font-size:10.5pt;letter-spacing:.3em;text-transform:uppercase;color:#E7C873;line-height:1.3}
.axc h1{font-family:"Noto Serif Display","Noto Serif",serif;font-weight:700;color:#FFFDF8;line-height:1.04;margin:3mm 0 2.5mm;letter-spacing:.005em}
.axc .s{font-size:12.5pt;line-height:1.45;max-width:150mm;margin:0 auto;text-wrap:balance;color:#F7F2EC}
.axc .st{position:absolute;left:24mm;right:24mm;top:238mm;display:flex;justify-content:center;border-top:.3mm solid #CFAA2F;border-bottom:.3mm solid #CFAA2F;padding:3.2mm 0;background:rgba(78,10,14,.35)}
.axc .st div{flex:1;font-size:9pt;color:#F7F2EC;line-height:1.35}.axc .st div+div{border-left:.2mm solid rgba(231,200,115,.6)}
.axc .st b{display:block;font:700 19pt/1.15 "Noto Serif Display","Noto Serif",serif;color:#E7C873}
.axc .rg{position:absolute;left:0;right:0;bottom:-6mm;opacity:.09}.axc .rg svg{width:150mm;height:auto}
.axc .ed{position:absolute;left:0;right:0;bottom:16mm;font-size:9pt;letter-spacing:.06em;color:#E7C873}
.axc .em2{width:74mm;margin:38mm auto 9mm}.axc .tag{font:700 23pt/1.25 "Noto Serif Display","Noto Serif",serif;color:#FFFDF8}
.axc .ads{width:146mm;margin:14mm auto 0;text-align:left}.axc .ads a{display:block;color:#F7F2EC;text-decoration:none;border:.3mm solid #CFAA2F;padding:5mm 6mm;margin:0 0 4mm;background:rgba(78,10,14,.35)}
.axc .ads b{display:block;font-size:15pt;color:#E7C873}.axc .ads span{font-size:10pt}
'''
def cover(title, kicker, sub, stats, edition):
    """stats: up to three (big, small) pairs"""
    n = len(title); size = 64 if n <= 9 else 52 if n <= 14 else 42 if n <= 22 else 34 if n <= 32 else 28
    st = ''.join(f'<div><b>{e(a)}</b>{e(b)}</div>' for a, b in stats)
    return (f'<section class="axc"><div class="rg">{svg("rang-ghar-ivory.svg")}</div><div class="fr"></div><div class="wmk">{svg("wordmark-reversed.svg").replace('viewBox="0 0 1600 480"', 'viewBox="125 150 1060 180"')}</div>{rays()}{insignia("em")}'
            f'<div class="tt"><p class="k">{e(kicker)}</p><h1 style="font-size:{size}pt">{e(title)}</h1><p class="s">{e(sub)}</p></div><div class="st">{st}</div><p class="ed">{e(edition)} · axomrank.com</p></section>')
BACK_TEXT = {'mock.axomrank.com': 'Sit the same papers against the clock and see a subject-wise report.', 'pyq.axomrank.com': 'Practise past questions of Assam exams, sorted by topic.', 'download.axomrank.com': 'Get original question papers, syllabus guides and more free books.'}
def back():
    ads = ''.join(f'<a href="https://{s}/"><b>{s}</b><span>{BACK_TEXT[s]}</span></a>' for _, s in SITES)
    return f'<section class="axc" style="break-after:auto"><div class="rg">{svg("rang-ghar-ivory.svg")}</div><div class="fr"></div>{insignia("em2")}<p class="tag">Rooted in Assam.<br>Rising with You.</p><div class="ads">{ads}</div><p class="ed">Free from AxomRank · axomrank.com</p></section>'

def maths_text(s, times=False):
    """plain-typed powers and roots (2^5, sqrt(3), 2 times 35) in already escaped text; LaTeX between \\( \\) is left for KaTeX"""
    def f(t):
        t = re.sub(r'\^(?=[²³¹⁰⁴-⁹⁻ⁿ])', '', t)
        t = re.sub(r'\bsqrt\(', '√(', t); t = re.sub(r'√\((\w+)\)', r'√\1', t)
        if times: t = re.sub(r'(?<=[\d)]) times (?=[\d(])', ' × ', t)
        t = re.sub(r'(?<=[\w)])\^\((-?[\w^+-]+)\)', lambda m: '<sup>' + re.sub(r'\^(\w+)', r'<sup>\1</sup>', m[1]) + '</sup>', t)
        return re.sub(r'(?<=[\w)])\^(-?\w+)', r'<sup>\1</sup>', t)
    return ''.join(p if p.startswith('\\(') else f(p) for p in re.split(r'(\\\(.*?\\\))', s, flags=re.S))

KATEX = ('<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css"><script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>'
         '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{delimiters:[{left:\'\\\\(\',right:\'\\\\)\',display:false}],throwOnError:false})"></script>')

def print_pdf(html_file, pdf):
    import shutil, subprocess, tempfile
    prof = tempfile.mkdtemp(prefix='chrome_pdf_')
    try: subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--no-pdf-header-footer', '--allow-file-access-from-files', '--virtual-time-budget=30000',
                         f'--user-data-dir={prof}', f'--print-to-pdf={pdf}', Path(html_file).as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally: shutil.rmtree(prof, ignore_errors=True)
    return Path(pdf)

def sheet(tmp, name, body):
    """a cover or back cover as a one-page PDF"""
    f = Path(tmp) / f'{name}.html'
    f.write_text(f'<!doctype html><meta charset="utf-8"><style>@page{{size:A4;margin:0}}body{{margin:0}}{CSS}</style>{body}')
    return print_pdf(f, Path(tmp) / f'{name}.pdf')

def join(parts, out, title):
    """put PDFs together, keeping the contents links working (pdfunite loses them). parts: (bookmark or None, pdf)"""
    import pymupdf
    d = pymupdf.open(); toc = []
    for mark, f in parts:
        with pymupdf.open(f) as s:
            base = len(d); links = [(n, l) for n, p in enumerate(s) for l in p.get_links()]; d.insert_pdf(s, links=False, annots=False)
            if mark: toc.append([1, mark, base + 1])
            for n, l in links:
                if isinstance(l.get('page'), int) and 0 <= l['page'] < len(s):
                    to = l.get('to'); d[base + n].insert_link({'kind': pymupdf.LINK_GOTO, 'from': l['from'], 'page': base + l['page'], 'to': to if isinstance(to, pymupdf.Point) else pymupdf.Point(0, 0)})
                    if mark and re.fullmatch(r't\d+|[ps]\d+', l.get('nameddest') or ''): toc.append([2, ' '.join(s[n].get_textbox(l['from']).split()), base + l['page'] + 1])
                elif str(l.get('uri', '')).startswith('http'): d[base + n].insert_link({'kind': pymupdf.LINK_URI, 'from': l['from'], 'uri': l['uri']})
    d.set_toc(toc); d.set_metadata({'title': title, 'author': 'AxomRank'}); d.save(out, garbage=3, deflate=True, use_objstms=1); d.close()

def finish(pdf, title):
    """ebooks: add the back cover, then the mark and footer"""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / 'in.pdf'; raw.write_bytes(Path(pdf).read_bytes())
        join([(title, raw), (None, sheet(tmp, 'back', back()))], pdf, title + ' | AxomRank')
    import pymupdf
    with pymupdf.open(pdf) as d: n = len(d)
    return brand(pdf, (0, n - 1))

def brand(pdf, plain=()):
    """page mark, footer advert with links, and page numbers on every page but the covers (plain: 0-based page numbers)"""
    import pymupdf
    from fontTools import subset, ttLib
    F = '/usr/share/fonts/truetype/noto/NotoSans-'; MAROON = (.502, .082, .102); GREY = (.36, .31, .28)
    def font(name, text):
        t = ttLib.TTFont(F + name); u = subset.Subsetter(subset.Options(layout_features=[], hinting=False)); u.populate(text=text); u.subset(t)
        b = io.BytesIO(); t.save(b); return pymupdf.Font(fontbuffer=b.getvalue())
    d = pymupdf.open(pdf)
    if MARK in (d.metadata.get('keywords') or ''): return len(d)
    reg = font('Regular.ttf', ''.join(a for a, _ in SITES) + ' :'); bold = font('Bold.ttf', 'AxomRank0123456789' + ''.join(s for _, s in SITES))
    W, H = d[min(1, len(d) - 1)].rect.br; fs = 7.2
    # the mark
    s = (A / 'rang-ghar-maroon.svg').read_text().replace('<path ', '<path fill-opacity=".07" ')
    logo = pymupdf.open('pdf', pymupdf.open(stream=s.encode(), filetype='svg').convert_to_pdf())
    C = pymupdf.open(); p = C.new_page(width=200, height=160); h = 170 * logo[0].rect.height / logo[0].rect.width
    p.show_pdf_page(pymupdf.Rect(15, 5, 185, 5 + h), logo, 0); z = 170 / bold.text_length('AxomRank', 1)
    w = pymupdf.TextWriter(p.rect); w.append((15, 5 + h + z * .95), 'AxomRank', font=bold, fontsize=z); w.write_text(p, color=MAROON, opacity=.07)
    # the footer strip
    T = pymupdf.open(); p = T.new_page(width=W, height=24); p.draw_line((40, 1), (W - 40, 1), color=(.81, .667, .184), width=.8)
    x = 40; spots = []; gap = 10; a, b = pymupdf.TextWriter(p.rect), pymupdf.TextWriter(p.rect)
    for lab, site in SITES:
        x0 = x; a.append((x, 13), lab + ': ', font=reg, fontsize=fs); x += reg.text_length(lab + ': ', fs); b.append((x, 13), site, font=bold, fontsize=fs); x += bold.text_length(site, fs); spots.append((x0, x, site)); x += gap
    a.write_text(p, color=GREY); b.write_text(p, color=MAROON)
    for n, p in enumerate(d):
        if n in plain: continue
        if not p.is_wrapped: p.wrap_contents()
        cw = .56 * W; p.show_pdf_page(pymupdf.Rect((W - cw) / 2, (H - cw * .8) / 2, (W + cw) / 2, (H + cw * .8) / 2), C, 0)
        y = H - 33; p.show_pdf_page(pymupdf.Rect(0, y, W, y + 24), T, 0)
        t = pymupdf.TextWriter(p.rect); k = str(n + 1); t.append((W - 40 - bold.text_length(k, 9), y + 13.5), k, font=bold, fontsize=9); t.write_text(p, color=MAROON)
        for x0, x1, site in spots: p.insert_link({'kind': pymupdf.LINK_URI, 'from': pymupdf.Rect(x0, y + 3, x1, y + 18), 'uri': f'https://{site}/'})
    M = d.metadata; M['keywords'] = MARK; M['author'] = 'AxomRank'; d.set_metadata(M); n = len(d)
    out = Path(str(pdf) + '.tmp'); d.save(out, garbage=3, deflate=True, use_objstms=1); d.close(); out.replace(pdf); return n
