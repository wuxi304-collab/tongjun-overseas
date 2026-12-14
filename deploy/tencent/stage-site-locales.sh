#!/usr/bin/env bash
# Prepare only. Before activating, require a verified ICP approval for the domain
# and validate the www origin in the live RFQ service. No public switch in this script.
set -euo pipefail
site=/var/www/exoticalloycn
baseline="$site/releases/652ac28f6ef36dad5821694a76f6ca401ee1bb5b"
src="$(cd "$(dirname "$0")/../.." && pwd)"
[[ "$(readlink -e "$site/current")" == "$baseline" ]]
[[ -f "$baseline/.well-known/release.json" ]]
rev="$(git -C "$src" rev-parse --short=12 HEAD)"
candidate="$site/releases/$(basename "$baseline")-i18n-$rev"
[[ ! -e "$candidate" ]]
install -d -m 0755 -o root -g www-data "$candidate"
cp -a "$baseline/." "$candidate/"
python3 "$src/scripts/build-site-locales.py" build "$candidate"
python3 "$src/scripts/build-site-locales.py" verify "$candidate"
python3 "$src/scripts/growth-locale-gate.py" "$candidate"
cmp "$baseline/assets/site.js" "$candidate/assets/site.js"
grep -q 'mailto:ask2205@outlook.com' "$candidate/rfq.html"
grep -Fq 'class="tj-primary" href="/rfq?source=locale-zh"' "$candidate/zh/rfq.html"
grep -q 'https://www.exoticalloycn.com/' "$candidate/robots.txt"
for f in "$candidate"/*.html; do [[ -s "$f" ]]; done
[[ "$(readlink -e "$site/current")" == "$baseline" ]]
printf 'STAGED_NOT_ACTIVE %s\n' "$candidate"
