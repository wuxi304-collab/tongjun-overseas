"""Offline overlay release gate. Usage: python3 scripts/growth-locale-gate.py PATH_TO_OVERLAY"""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys
import unicodedata
from xml.etree import ElementTree as ET

site = import_module('build-site-locales')
audit = import_module('growth-website-audit')


class Page(audit.Page):
    def __init__(self):
        super().__init__()
        self.issues = []
        self.head = self.switch = False
        self.counts = Counter()
        self.choices = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('html', 'head', 'body'):
            self.counts[tag] += 1
        if tag == 'head':
            self.head = True
        if tag == 'body':
            self.head = False
        if tag == 'base':
            self.issues.append('unexpected-base')
        if tag in ('html', 'link', 'a') and len(a) != len(attrs):
            self.issues.append('duplicate-attribute')
        if tag == 'link':
            rel = (a.get('rel') or '').lower().split()
            if 'canonical' in rel or ('alternate' in rel and 'hreflang' in a):
                if not self.head or not a.get('href') or rel != [a.get('rel')]:
                    self.issues.append('invalid-head-link')
        if tag == 'nav' and 'tj-lang' in (a.get('class') or '').split():
            self.switch = True
            self.counts['switch'] += 1
        if tag == 'a' and self.switch:
            self.choices.append(tuple(a.get(k) for k in ('lang','hreflang','href','aria-current')))
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == 'nav':
            self.switch = False
        if tag == 'head':
            self.head = False
        super().handle_endtag(tag)


def tokens(text):
    norm = unicodedata.normalize('NFKC', text).upper()
    return Counter(re.findall(
        r'(?:GB/T|ASTM|ASME|EN|JIS|UNS|ISO)\s*[A-Z-]*\d+(?:[.-]\d+)*|'
        r'[A-Z]+-\d+[A-Z]*|\d+(?:\.\d+)?[A-Z]*', norm))


def locs(path):
    return Counter(n.text for n in ET.parse(path).findall(
        '{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc'))


def check(root):
    errors, hashes = [], {}
    def require(ok, key):
        if not ok:
            errors.append(key)

    identity = json.loads((root/'.well-known/release.json').read_text(encoding='utf8'))
    for key, value in {'buyer_guide_sha256':sha256((site.ROOT/'content/buyer-material-guides.json').read_bytes()).hexdigest(),
                       'source_commit':site.BASE_COMMIT, 'canonical_origin':site.ORIGIN,
                       'static_overlay':site.RELEASE, 'locale_catalog_sha256':sha256(
                           (site.ROOT/'content/site-locales.json').read_bytes()).hexdigest()}.items():
        require(identity.get(key) == value, 'release:'+key)
    base = locs(site.ROOT/'sitemap.xml')
    expected = Counter(s.replace(site.OLD,site.ORIGIN,1) for s in base.elements())
    require(len(expected)==46 and locs(root/'sitemap.xml') == expected, 'legacy-sitemap')
    translated = Counter(site.ORIGIN+site.path_for(c,r) for c in site.LOCALES for r in site.ROUTES)
    require(locs(root/'sitemap-languages.xml') == translated, 'localized-sitemap')
    # Pin two reviewed source-catalog anchors independently of generated HTML.
    require(site.LOCALES['ja']['brand'] == 'トンジュン金属', 'catalog:ja-brand')
    for code, loc in site.LOCALES.items():
        nickel_lead = loc['pages'][site.ROUTES.index('nickel-alloys')][1]
        require({'625','825','C-22','C-276'} <= set(tokens(nickel_lead)), 'catalog:' + code + ':nickel-anchor')
    require(set(site.LANGS)=={'en',*audit.LANG.values()} and tuple(site.ROUTES)==audit.ROUTES, 'route-contract')
    for idx, route in enumerate(site.ROUTES):
        urls = {c:site.path_for(c,route) for c in site.LANGS}
        alternatives = {c:site.ORIGIN+p for c,p in urls.items()}
        alternatives['x-default'] = alternatives['en']
        require(alternatives['en'] in expected, 'absent:'+route)
        for code, path in urls.items():
            file = root/path.lstrip('/') if path.endswith('/') else root/(path.lstrip('/')+'.html')
            if path.endswith('/'):
                file = file/'index.html'
            if not file.is_file():
                errors.append(path+':missing')
                continue
            data = file.read_bytes()
            hashes[path] = sha256(data).hexdigest()
            p = Page()
            p.feed(data.decode('utf8'))
            p.close()
            errors.extend(path+':'+e for e in p.issues)
            require(all(p.counts[k]==1 for k in ('html','head','body','switch')), path+':structure')
            require(p.lang == code, path+':lang')
            require(p.canonicals == [site.ORIGIN+path], path+':canonical')
            require(not p.duplicate_alternate and p.alternates == alternatives, path+':alternates')
            choices = [(c,c,u,'page' if c==code else None) for c,u in urls.items()]
            require(p.choices==choices, path+':switch')
            guide = site.buyer_guide(code, route).encode('utf8')
            require(data.count(b'id="tj-material-guide"') == bool(guide)
                    and (not guide or data.count(guide) == 1), path+':buyer-guide')
            if code == 'en':
                continue
            loc = site.LOCALES[code]
            require(data == site.render(code,idx).encode('utf8'), path+':render-drift')
            for key in ('pages','buyer_qa'):
                ref, cur = site.LOCALES['zh-CN'][key], loc[key]
                if key=='buyer_qa' and route not in ref:
                    continue
                part = idx if key=='pages' else route
                for n, (x,y) in enumerate(zip(ref[part],cur[part],strict=True)):
                    label = f'{path}:{key}:{n}'
                    require(tokens(x)==tokens(y),label+':numbers-or-standards')
                    if code!='zh-CN':
                        require(x.strip()!=y.strip() and '同钧金属' not in y,label+':source-fallback')
    return {'status':'FAIL' if errors else 'PASS','errors':errors,'sha256':hashes,
            'scope':'Static overlay only; Chinese source parity, not semantic translation or official brand approval.'}


if __name__ == '__main__':
    result = check(Path(sys.argv[1]))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(bool(result['errors']))

