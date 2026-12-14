"""Exercise the real built overlay and temporary mutated copies, not live URLs."""
import importlib
import shutil
import sys
import tempfile
from pathlib import Path

gate = importlib.import_module('growth-locale-gate')


def run(source):
    clean = gate.check(source)
    if clean['errors'] or len(clean['sha256']) != 35:
        raise RuntimeError(clean['errors'])
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)
        for item in ('.well-known/release.json','sitemap.xml','sitemap-languages.xml',*[
                path.lstrip('/')+('index.html' if path.endswith('/') else '.html')
                for path in clean['sha256']]):
            (copy/item).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source/item,copy/item)

        def mutate(file, token, replacement, reason):
            path = copy/file
            original = path.read_bytes()
            if token.encode() not in original:
                raise RuntimeError('fixture drift: '+token)
            path.write_bytes(original.replace(token.encode(),replacement.encode(),1))
            errors = gate.check(copy)['errors']
            if reason not in errors:
                raise RuntimeError((reason,errors))
            print('REJECTED',reason)
            path.write_bytes(original)

        mutate('heavy-plate.html','id="tj-material-guide"','id="bad-guide"','/heavy-plate:buyer-guide')
        mutate('ja/nickel-alloys.html','ASME SB-575','ASME SB-574','/ja/nickel-alloys:buyer-guide')
        mutate('index.html','<html lang="en">','<html>','/:lang')
        mutate('index.html','rel="canonical"','rel="icon"','/:canonical')
        mutate('index.html','</head>','<link rel="alternate" hreflang="ja" href="/wrong"></head>', '/:alternates')
        mutate('index.html','</body>','<link rel="canonical" href="/"></body>','/:invalid-head-link')
        mutate('index.html','hreflang="ja" href="/ja/"','hreflang="ja" href="/ko/"','/:switch')
        mutate('ja/index.html','トンジュン金属','同钧金属','/ja/:render-drift')
        mutate('ja/nickel-alloys.html','C-276','C-277','/ja/nickel-alloys:render-drift')
        mutate('sitemap.xml','/about</loc>','/</loc>','legacy-sitemap')
        mutate('.well-known/release.json',gate.site.BASE_COMMIT,'0'*40,'release:source_commit')
        ja = gate.site.LOCALES['ja']['pages']
        ja[2],ja[3] = ja[3],ja[2]
        try:
            if not {'/ja/heavy-plate:render-drift','catalog:ja:nickel-anchor'} <= set(gate.check(copy)['errors']):
                raise RuntimeError('catalog swap accepted')
            print('REJECTED catalog swap')
        finally:
            ja[2],ja[3] = ja[3],ja[2]
        brand = gate.site.LOCALES['ja']['brand']
        gate.site.LOCALES['ja']['brand'] = '同钧金属'
        try:
            if 'catalog:ja-brand' not in gate.check(copy)['errors']:
                raise RuntimeError('catalog brand regression accepted')
            print('REJECTED catalog brand regression')
        finally:
            gate.site.LOCALES['ja']['brand'] = brand
        if gate.check(copy)!=clean:
            raise RuntimeError('not restored')
    for x, y in [('ASTM A240','ASTM B240'),('GB/T 713.7','GB/T 713.8'),('C-276','C-277')]:
        if gate.tokens(x)==gate.tokens(y):
            raise RuntimeError('identifier drift: '+x)
    print('PASS: real 35-page overlay, 13 mutations rejected, 3 identifier comparisons')


if __name__=='__main__':
    run(Path(sys.argv[1]))

