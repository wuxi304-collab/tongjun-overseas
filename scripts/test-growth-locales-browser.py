"""Read-only Chromium smoke against an isolated multilingual artifact, no external requests."""
import argparse, json, pathlib, threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, urlunsplit
from playwright.sync_api import sync_playwright
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('artifact',type=pathlib.Path)
parser.add_argument('output',type=pathlib.Path)
parser.add_argument('--candidate-commit',required=True)
parser.add_argument('--browser',help='Optional installed Chromium executable')
args=parser.parse_args()
root = args.artifact.resolve(strict=True)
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
data={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'tested_candidate':args.candidate_commit,'runtime':'headless Chromium '+version,'scope':'Real built static files, loopback-only HTTP; no production, external requests or form POSTs. Desktop and emulated viewport, not physical devices.','pages':rows,'navigation_roundtrips':hops}
args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'cases':len(rows),'failed':[{k:x[k] for k in ('width','path','issues','overflow')} for x in rows if x['issues']],'roundtrips':len(hops)},ensure_ascii=False))

raise SystemExit(1 if any(r['issues'] for r in rows) else 0)
