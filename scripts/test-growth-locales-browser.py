"""Read-only Chromium smoke against an isolated multilingual artifact, no external requests."""
import argparse, hashlib, json, pathlib, threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, urlunsplit
from playwright.sync_api import sync_playwright
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('artifact',type=pathlib.Path)
parser.add_argument('output',type=pathlib.Path)
parser.add_argument('--candidate-commit',required=True)
parser.add_argument('--browser',help='Optional installed Chromium executable')
parser.add_argument('--buyer-catalog',type=pathlib.Path)
parser.add_argument('--screenshots',type=pathlib.Path,help='Optional folder for Japanese product-card screenshots')
args=parser.parse_args()
guides=json.loads(args.buyer_catalog.read_text()) if args.buyer_catalog else {}
if args.screenshots: args.screenshots.mkdir(parents=True,exist_ok=True)
guide_rows=[]
expected_hosts={'heavy-plate':'otke-cdn.outokumpu.com','nickel-alloys':'haynesintl.com'}
root = args.artifact.resolve(strict=True)
artifact_guide_hash = None
if args.buyer_catalog:
    artifact_guide_hash = hashlib.sha256(args.buyer_catalog.read_bytes()).hexdigest()
    identity = json.loads((root/'.well-known/release.json').read_text())
    if identity.get('buyer_guide_sha256') != artifact_guide_hash:
        parser.error('Artifact release metadata does not match the supplied buyer catalog')
langs = {'en':'','zh-CN':'zh/','ko':'ko/','ja':'ja/','de':'de/'}
routes = ('','about','heavy-plate','nickel-alloys','precision-strip','quality','rfq')
class Static(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(root), **k)
    def log_message(self,*a): pass
    def do_GET(self):
        parsed = urlsplit(self.path)
        f = root / parsed.path.lstrip('/')
        if f.with_suffix('.html').is_file() and not f.is_dir():
            self.path = urlunsplit(('', '', parsed.path + '.html', parsed.query, ''))
        return super().do_GET()
server = ThreadingHTTPServer(('127.0.0.1',0), Static)
threading.Thread(target=server.serve_forever, daemon=True).start()
origin = 'http://127.0.0.1:' + str(server.server_port)
rows=[]; hops=[]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=args.browser,headless=True,args=['--no-sandbox'])
    version=b.version
    for width,height in [(390,844),(1440,900)]:
        ctx=b.new_context(viewport={'width':width,'height':height})
        def isolate(route):
            if route.request.url.startswith(origin+'/') and route.request.method=='GET': route.continue_()
            else: route.abort()
        ctx.route('**/*',isolate)
        page=ctx.new_page()
        for lang,prefix in langs.items():
            for route in routes:
                url=origin+'/'+prefix+route
                res=page.goto(url,wait_until='load')
                page.evaluate('document.fonts.ready.then(() => true)')
                info=page.evaluate("""() => ({lang:document.documentElement.lang, title:document.querySelector('main h1, h1')?.textContent.trim(), overflow:document.documentElement.scrollWidth-innerWidth, switchLinks:document.querySelectorAll('nav.tj-lang a').length, japaneseBrand:document.querySelector('.tj-brand')?.textContent.trim() ?? null, missingLoadedImage:[...document.images].filter(x=>x.complete && x.currentSrc.startsWith(location.origin) && x.naturalWidth===0).length})""")
                issues=[]
                if res.status!=200: issues.append('status')
                if info['lang']!=lang: issues.append('html_lang')
                if not info['title']: issues.append('visible_heading')
                if info['overflow']>1: issues.append('document_horizontal_overflow')
                if info['switchLinks']!=5: issues.append('language_switch')
                if lang=='ja' and info['japaneseBrand']!='トンジュン金属': issues.append('japanese_brand')
                if info['missingLoadedImage']: issues.append('local_image_failed')
                rows.append(dict(width=width,path='/'+prefix+route,status=res.status,issues=issues,**info))
                if route in guides:
                    card=page.locator('main .tj-material-evidence, .tj-evidence-wrap .tj-material-evidence')
                    defects=[]
                    if card.count()!=1 or not card.is_visible():
                        defects.append('one_visible_guide')
                    else:
                        copy=guides[route]['copy'][lang]
                        link=card.get_by_role('link',exact=True,name=copy[2])
                        if card.get_by_role('heading',level=2).inner_text()!=copy[0]: defects.append('localized_heading')
                        if card.locator('p').inner_text()!=copy[1]: defects.append('localized_body')
                        if any(token not in card.inner_text() for token in guides[route]['tokens']): defects.append('technical_tokens')
                        if link.count()!=1 or not link.is_visible():
                            defects.append('visible_source_link')
                        else:
                            dest=urlsplit(link.get_attribute('href') or '')
                            if dest.scheme!='https' or dest.netloc!=expected_hosts[route]: defects.append('official_https_source')
                            link.focus()
                            if not link.evaluate("x=>document.activeElement===x&&x.matches(':focus-visible')"): defects.append('keyboard_focus')
                            link.blur()
                        fit=card.evaluate("""x=>{const r=x.getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1&&x.scrollWidth<=x.clientWidth+1}""")
                        if not fit: defects.append('guide_horizontal_fit')
                        if lang=='ja' and args.screenshots and not defects:
                            card.screenshot(path=str(args.screenshots/f'ja-{route}-{width}.png'),animations='disabled')
                    guide_rows.append(dict(width=width,locale=lang,path='/' + prefix + route,issues=defects))
        for s in ('heavy-plate','rfq'):
            page.goto(origin+'/'+s,wait_until='domcontentloaded')
            for lang,prefix in langs.items():
                if lang=='en':continue
                page.locator('nav.tj-lang a[hreflang="'+lang+'"]').click()
                page.wait_for_url(origin+'/'+prefix+s)
                if s=='rfq':
                    assert page.locator('a.tj-primary').get_attribute('href') == '/rfq?source=locale-' + prefix.rstrip('/')
                page.locator('nav.tj-lang a[hreflang="en"]').click()
                page.wait_for_url(origin+'/'+s)
                hops.append(dict(width=width,route=s,locale=lang,status='PASS'))
        ctx.close()
    b.close()
server.shutdown()
data={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'tested_candidate':args.candidate_commit,'runtime':'headless Chromium '+version,'scope':'Real built static files, loopback-only HTTP; no production, external requests or form POSTs. Desktop and emulated viewport, not physical devices.','pages':rows,'navigation_roundtrips':hops,'buyer_guide_catalog_sha256':artifact_guide_hash,'buyer_guides':guide_rows,'screenshot_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.screenshots.glob('ja-*-*.png'))} if args.screenshots else {}}
args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'cases':len(rows),'failed':[{k:x[k] for k in ('width','path','issues','overflow')} for x in rows if x['issues']],'roundtrips':len(hops),'buyer_guides':len(guide_rows),'buyer_failures':[x for x in guide_rows if x['issues']]},ensure_ascii=False))

raise SystemExit(1 if any(r['issues'] for r in rows+guide_rows) else 0)
