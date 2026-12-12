"""Shared page frame (head, brand bar, footer) for the generated pages of pyq.axomrank.com."""
from html import escape

SITE = 'https://pyq.axomrank.com'
NAV = [('practice', 'Practice'), ('book', 'Book'), ('download', 'Download'), ('dashboard', 'Analysis')]
FOOTER = ('AxomRank · Proprietor: Angsuman Das · Contact: '
          '<a href="mailto:angsuman.das@rgu.ac.in">angsuman.das@rgu.ac.in</a> · +91 78965 05109')


def head(title, description, path, root='../', extra=''):
    """path is the page's URL path without the domain, e.g. 'download/'."""
    t = escape(title)
    d = escape(description)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<meta name="theme-color" content="#80151A">
<link rel="icon" href="{root}favicon.ico" sizes="any">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}apple-touch-icon.png">
<link rel="manifest" href="{root}site.webmanifest">
<link rel="canonical" href="{SITE}/{path}">
<meta property="og:site_name" content="AxomRank">
<meta property="og:type" content="website">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{SITE}/{path}">
<meta property="og:image" content="{SITE}/assets/og-pyq.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;700&family=Noto+Sans+Bengali:wght@400;700&display=swap">
<link rel="stylesheet" href="{root}assets/brand.css">
{extra}</head>
<body>
'''


def bar(current, root='../'):
    links = ''.join(
        f'<a href="{root}{slug}/"' + (' aria-current="page"' if slug == current else '') + f'>{name}</a>'
        for slug, name in NAV)
    return f'''<header class="axr-bar"><div class="axr-bar__in">
<a class="axr-bar__brand" href="{root}" aria-label="AxomRank PYQ home"><img src="{root}assets/wordmark-reversed.svg" alt="AxomRank" width="160" height="48"></a>
<span class="axr-bar__site">PYQ</span>
<nav aria-label="Sections">{links}</nav>
<img class="axr-bar__insignia" src="{root}assets/insignia-gold.svg" alt="" width="52" height="36">
</div></header>
'''


def foot(root='../'):
    return f'''<footer class="axr-foot"><div class="axr-foot__in">
<picture><source srcset="{root}assets/rang-ghar-ivory.svg" media="(prefers-color-scheme: dark)"><img class="axr-foot__mark" src="{root}assets/rang-ghar-maroon.svg" alt="" width="40" height="40"></picture>
<span class="axr-foot__line">{FOOTER}<br>Question booklets belong to the examining bodies. Answers marked as worked solutions are AxomRank's own, not official keys.</span>
<span class="axr-foot__sign">Rooted in Assam. Rising with You.</span>
</div></footer>
'''
