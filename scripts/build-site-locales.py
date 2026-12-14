"""Materialize a reversible, static multilingual release on a copy of the R15.26 artifact."""
import hashlib
import html
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OLD = 'https://exoticalloycn.com'
ORIGIN = 'https://www.exoticalloycn.com'
BASE_COMMIT = '652ac28f6ef36dad5821694a76f6ca401ee1bb5b'
ROUTES = ['', 'about', 'heavy-plate', 'nickel-alloys', 'precision-strip', 'quality', 'rfq']
LANGS = {'en':'English', 'zh-CN':'简体中文', 'ko':'한국어', 'ja':'日本語', 'de':'Deutsch'}
LOCALES = json.loads((ROOT / 'content/site-locales.json').read_text(encoding='utf-8'))
ASSET = 'assets/i18n-tongjun.css'
GUIDES = json.loads((ROOT / 'content/buyer-material-guides.json').read_text(encoding='utf-8'))
EVIDENCE = {r['evidence_id']: r for r in json.loads(
    (ROOT / 'docs/growth-os/material-evidence.json').read_text(encoding='utf-8'))['records'] if 'evidence_id' in r}
RELEASE = 'R15.26-i18n.1'

def path_for(code, route):
    return '/' + ((LOCALES[code]['prefix'] + '/') if code != 'en' else '') + route

def links(code, route, label):
    items = []
    for lang, name in LANGS.items():
        current = ' aria-current="page"' if lang == code else ''
        items.append(f'<a lang="{lang}" hreflang="{lang}" href="{path_for(lang, route)}"{current}>{name}</a>')
    return f'<nav class="tj-lang" aria-label="{html.escape(label, quote=True)}">' + ''.join(items) + '</nav>'

def tags(route):
    return ''.join(
        f'<link rel="alternate" hreflang="{code}" href="{ORIGIN}{path_for(code if code != "x-default" else "en", route)}">\n'
        for code in [*LANGS, 'x-default'])

def buyer_guide(code, route):
    if route not in GUIDES:
        return ''
    row = GUIDES[route]
    ref = EVIDENCE[row['reference']]
    if ref.get('evidence_status') != 'MANUFACTURER_REFERENCE' or ref.get('tested_sourcing') is not None:
        raise ValueError('Unexpected buyer-guide evidence status')
    url = ref['source']
    if not re.fullmatch(r'https://(?:otke-cdn[.]outokumpu[.]com|haynesintl[.]com)/[^<>"\s]+', url):
        raise ValueError('Unapproved buyer-guide evidence link')
    values = row['copy'][code]
    if not all(token in ' '.join(values) for token in row['tokens']):
        raise ValueError('Buyer-guide technical identifiers changed: '+code+'/'+route)
    title, body, link = map(html.escape, values)
    return (f'<section class="tj-buyer-qa tj-material-evidence" aria-labelledby="tj-material-guide">'
            f'<h2 id="tj-material-guide">{title}</h2><p>{body}</p>'
            f'<a href="{html.escape(url, quote=True)}">{link}</a></section>')


def render(code, idx):
    row=LOCALES[code]
    route=ROUTES[idx]
    nav=row['labels']
    esc=html.escape
    title, lead, *checks=map(esc,row['pages'][idx])
    heading = title
    if code == 'ja' and idx == 0:
        first, separator, second = title.partition('\u30fb')
        if separator:
            heading = f'<span class="tj-title-ja-line">{first}{separator}</span><span class="tj-title-ja-line">{second}</span>'
    path=path_for(code,route)
    brand=esc(row['brand'])
    menu=''.join(f'<a href="{path_for(code, r)}"'+(' aria-current="page"' if j==idx else '')+f'>{esc(nav[j])}</a>' for j,r in enumerate(ROUTES))
    ctalink = f"/rfq?source=locale-{row['prefix']}" if route == 'rfq' else path_for(code,'rfq')
    cta = nav[8] if route == 'rfq' else nav[6]
    accord = ''.join(f'<li>{v}</li>' for v in checks)
    shortcuts = ''.join(
        f'<a class="tj-card" href="{path_for(code,ROUTES[j])}"><strong>{esc(row["pages"][j][0])}</strong><span>{esc(row["pages"][j][1])}</span></a>'
        for j in (2,3,4)) if idx == 0 else ''
    qa = ''
    if route in row['buyer_qa']:
        q, answer, evidence = map(esc, row['buyer_qa'][route])
        qa = (f'<section class="tj-buyer-qa" aria-labelledby="buyer-question">'
              f'<p>{esc(row["buyer_qa_title"])}</p><h2 id="buyer-question">{q}</h2>'
              f'<p>{answer}</p><a href="{path_for("en",route)}" hreflang="en">{evidence}</a></section>')
    guide = buyer_guide(code,route)
    guide = '\n' + guide if guide else ''
    original = f'<a class="tj-original" href="{path_for("en",route)}" hreflang="en">{esc(nav[14])}</a>' if not qa else ''
    photo = '<picture><source media="(max-width:860px)" srcset="/assets/images/hero-special-metals-r15-24-mobile.webp"><img src="/assets/images/hero-special-metals-r15-24.webp" alt="" width="2560" height="1440" fetchpriority="high"></picture>' if idx==0 else ''
    return f'''<!doctype html>
<html lang="{code}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | Tongjun Special Metals</title><meta name="description" content="{lead}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{lead}">
<meta property="og:url" content="{ORIGIN}{path}"><meta property="og:type" content="website">
<link rel="canonical" href="{ORIGIN}{path}">
{tags(route)}<link rel="icon" href="/assets/favicon.svg"><link rel="stylesheet" href="/{ASSET}">
</head><body class="tj-local">
<a class="tj-skip" href="#main">{esc(nav[12])}</a>
<header><div class="tj-wrap tj-bar"><a class="tj-brand" href="{path_for(code,'')}"><img src="/assets/tongjun-logo.svg" alt="" width="30" height="30">{brand}</a>{links(code,route,nav[11])}</div>
<nav class="tj-wrap tj-menu" aria-label="{esc(nav[0])}">{menu}</nav></header>
<main id="main"><section class="tj-hero">{photo}<div class="tj-wrap tj-copy"><p class="tj-kicker">TONGJUN SPECIAL METALS / {idx+1:02}</p><h1>{heading}</h1><p class="tj-lead">{lead}</p>
<div class="tj-actions"><a class="tj-primary" href="{ctalink}">{esc(cta)}</a><a href="mailto:ask2205@outlook.com">{esc(nav[7])}</a></div></div></section>
<section class="tj-wrap tj-section"><h2>{esc(nav[13])}</h2><ol class="tj-checks">{accord}</ol>
{f'<div class="tj-cards">{shortcuts}</div>' if shortcuts else ''}
{qa}{guide}
{original}</section></main>
<footer><div class="tj-wrap tj-bottom"><span>Tongjun Metal Technology (Wuxi) Co., Ltd.</span><a href="/privacy">{esc(nav[9])}</a><a href="/terms">{esc(nav[10])}</a></div></footer>
</body></html>
'''

def run(out):
    def read(p): return p.read_text(encoding='utf-8')
    def write(p,s): p.write_text(s,encoding='utf-8',newline='\n')
    for rel in ('robots.txt','sitemap.xml','.well-known/release.json','assets/tongjun-logo.svg','assets/images/hero-special-metals-r15-24.webp','assets/images/hero-special-metals-r15-24-mobile.webp'):
        if not (out/rel).is_file(): raise ValueError(f'Missing baseline file: {rel}')
    meta = json.loads(read(out/'.well-known/release.json'))
    if meta['source_commit']!=BASE_COMMIT or meta['canonical_origin']!=OLD or 'static_overlay' in meta:
        raise ValueError('Baseline is not the live R15.26 source artifact')
    if set(LOCALES) != set(LANGS)-{'en'}: raise ValueError('Missing locale')
    for loc in LOCALES.values():
        qa = loc['buyer_qa']
        if set(qa) != {'heavy-plate','nickel-alloys','precision-strip','quality'} or any(len(row)!=3 or not all(isinstance(value,str) and value.strip() for value in row) for row in qa.values()):
            raise ValueError('Incomplete buyer Q&A')
        if len(loc['pages'])!=len(ROUTES) or len(loc['labels'])!=15 or any(len(p)!=5 or not all(x.strip() for x in p) for p in loc['pages']):
            raise ValueError('Incomplete translation')
        if (out/loc['prefix']).exists(): raise ValueError('Locale already exists')

    roots = sorted(out.glob('*.html'))
    if len(roots)!=50: raise ValueError('English baseline page count changed')
    for p in roots:
        original=read(p)
        # Only replace this domain at a URI boundary, never a hostname suffix.
        s=re.sub(r'https://exoticalloycn\.com(?=/|["<\s]|$)',ORIGIN,original)
        route='' if p.stem=='index' else p.stem
        if route in ROUTES:
            if s.count('</head>')!=1 or s.count('</header>')!=1:
                raise ValueError(f'Unrecognized English shell: {p.name}')
            s=s.replace('</head>',tags(route)+f'<link rel="stylesheet" href="/{ASSET}"></head>')
        if route in GUIDES:
            if s.count('</main>') != 1:
                raise ValueError(f'Unrecognized English content shell: {p.name}')
            s=s.replace('</main>','<div class="wrap tj-evidence-wrap">'+buyer_guide('en',route)+'</div></main>')
        if '</header>' in s and s.count('</header>')==1:
            if route not in ROUTES: s=s.replace('</head>',f'<link rel="stylesheet" href="/{ASSET}"></head>',1)
            s=s.replace('</header>',links('en',route if route in ROUTES else '','Choose language')+'</header>')
        if s != original: write(p,s)
    for rel in ('robots.txt','llms.txt','sitemap.xml','manifest.webmanifest'):
        p=out/rel
        if p.is_file():
            original=read(p)
            changed=original.replace(OLD,ORIGIN)
            if rel=='robots.txt': changed=changed.rstrip()+'\nSitemap: '+ORIGIN+'/sitemap-languages.xml\n'
            if changed!=original: write(p,changed)
    sm=''.join(f'<url><loc>{ORIGIN}{path_for(code,route)}</loc></url>\n' for code in LOCALES for route in ROUTES)
    write(out/'sitemap-languages.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+sm+'</urlset>\n')
    write(out/ASSET, read(ROOT/ASSET))
    for code,row in LOCALES.items():
        folder=out/row['prefix']
        folder.mkdir()
        for i,route in enumerate(ROUTES):
            write(folder/((route or 'index')+'.html'),render(code,i))
    meta.update(canonical_origin=ORIGIN, static_overlay=RELEASE,
                locale_catalog_sha256=hashlib.sha256((ROOT/'content/site-locales.json').read_bytes()).hexdigest(),
                buyer_guide_sha256=hashlib.sha256((ROOT/'content/buyer-material-guides.json').read_bytes()).hexdigest())
    write(out/'.well-known/release.json',json.dumps(meta,indent=2,sort_keys=True)+'\n')
    verify(out)

def verify(out):
    ns={'sm':'http://www.sitemaps.org/schemas/sitemap/0.9'}
    existing=ET.parse(out/'sitemap.xml').findall('sm:url/sm:loc',ns)
    new=ET.parse(out/'sitemap-languages.xml').findall('sm:url/sm:loc',ns)
    if len(existing)!=46 or any(not (x.text or '').startswith(ORIGIN+'/') for x in existing): raise ValueError('Old sitemap URLs not preserved')
    expected={ORIGIN+path_for(code,r) for code in LOCALES for r in ROUTES}
    if len(new)!=28 or {x.text for x in new} != expected: raise ValueError('Localized sitemap mismatch')
    for code in LANGS:
        directory=out if code=='en' else out/LOCALES[code]['prefix']
        for route in ROUTES:
            p=directory/((route or 'index')+'.html')
            text=p.read_text(encoding='utf-8')
            if 'lang="'+code+'"' not in text or 'href="'+ORIGIN+path_for(code,route)+'"' not in text: raise ValueError(f'Missing language or canonical: {p}')
            if code != 'en':
                has_qa = route in LOCALES[code]['buyer_qa']
                if has_qa != ('id="buyer-question"' in text):
                    raise ValueError(f'Buyer Q&A count mismatch: {p}')
                if has_qa and f'<a href="{path_for("en",route)}" hreflang="en">' not in text:
                    raise ValueError(f'Missing corresponding English reference: {p}')
            if tags(route) not in text: raise ValueError(f'Nonreciprocal hreflang: {p}')
            if code!='en' and ('<script' in text or '<form' in text or '<h1>' not in text): raise ValueError(f'Unexpected form/script or missing title: {p}')
    print('PASS: 28 localized pages, 7 reciprocal language clusters, 46 original sitemap URLs')

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in {'build','verify'}: raise SystemExit('usage: build-site-locales.py build|verify BUILD_OUTPUT_DIRECTORY')
    out=Path(sys.argv[2]).resolve(strict=True)
    if not out.is_dir() or out==ROOT or out==Path(out.anchor): raise SystemExit('Supply an isolated output copy')
    (run if sys.argv[1]=='build' else verify)(out)
