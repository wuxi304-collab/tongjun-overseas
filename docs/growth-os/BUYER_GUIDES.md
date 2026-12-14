# Procurement Q&A candidate

Two existing routes, five languages: 2205 plate procurement and C-276 product-form/specification scope. Each card links to the named manufacturer's actual product evidence. These are procurement checks, not Tongjun stock, authorization, grade substitution, or guaranteed dual certification. Native-language/editorial sign-off and production release remain outstanding.

On an isolated copy of the exact historical English build: overlay build PASS; 35-page structured check PASS; 13 deliberately corrupted variants rejected (including missing English card and changed Japanese ASME identifier); 8 exact scope checks PASS. Compared with the previous overlay, only the 10 intended HTML pages changed, purely by adding the cards; RFQ, its runtime script, robots and both sitemaps are byte-identical. This pass did not run a fresh browser visual review or change production.

## Chromium follow-up

Ran on the isolated built artifact from candidate `294b7a6`. At 390 and 1440 px, 70 page loads, 16 language-switch round trips and 20 procurement-card checks passed. The cards displayed the catalog text and technical identifiers, fit the viewport, and exposed a visible keyboard-focusable source link to the expected manufacturer domain. The QA browser was isolated to local GET requests: external link response, physical-phone rendering, native-language sign-off, and production are not verified by this run.

```sh
python scripts/test-growth-locales-browser.py /path/to/isolated/artifact /tmp/buyer-guide-browser-results.json \
  --candidate-commit 294b7a64e6e9bd303abd360772da0c8b0f2f4920 \
  --buyer-catalog content/buyer-material-guides.json --browser /path/to/chromium --screenshots /tmp/buyer-guide-shots
```

See [the browser evidence](buyer-guide-browser-results.json) for per-page results and screenshot hashes.
