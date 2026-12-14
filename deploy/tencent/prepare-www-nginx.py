"""Prepare (never install) the canonical www Nginx config from the active file."""
from pathlib import Path
import re
import sys
old, new = map(Path, sys.argv[1:])
data = old.read_text(encoding='utf-8')
for previous, replacement, count in [
    (r'(return\s+308\s+https://)exoticalloycn\.com(?=\$request_uri;)', r'\g<1>www.exoticalloycn.com', 2),
    (r'(?m)^(\s*server_name\s+)www\.exoticalloycn\.com;', r'\g<1>__TJ_OLD_REDIRECT__;', 1),
    (r'(?m)^(\s*server_name\s+)exoticalloycn\.com;', r'\g<1>www.exoticalloycn.com;', 1),
    (r'__TJ_OLD_REDIRECT__', 'exoticalloycn.com', 1),
]:
    data, found = re.subn(previous, replacement, data)
    if found != count: raise SystemExit(f'Unexpected live config match count ({found} not {count}): {previous}')
if not re.search(r'server_name www\.exoticalloycn\.com;\s*\n\s*root\s+/var/www/exoticalloycn/current;', data):
    raise SystemExit('Cannot confirm the www content root')
with new.open('x',encoding='utf-8',newline='\n') as file:
    file.write(data)
print('Prepared canonical www config; current Nginx unchanged.')
