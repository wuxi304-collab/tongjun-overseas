# G3 multilingual release gate

Status: **PARTIAL**. Candidate branch only. No public cutover, live RFQ, new indexing submission, physical mobile-device check or locale expert sign-off.

- Rebuilt exact historical production source `652ac28f6ef36dad5821694a76f6ca401ee1bb5b` in a fresh checkout with `npm run build:production`; complete baseline gates passed. That historical builder modifies its source copy: run it in a fresh worktree each time; repeating in a previously materialized tree did fail the CSS bundle input gate. Test the overlay on a copy of `_prod`, never on a live path.
- Applied the candidate overlay from `64976878e9dca548839850e2b70e76c8e6199fcf` (the gate changes add verification only and do not alter its HTML generator, catalog or CSS). All 35 pages in seven language clusters passed the new structured gate; 11 temporary artifact or catalog mutations were rejected, and all three technical identifier comparisons distinguished changed values. The old substring gate accepted wrong English document language, a conflicting second alternate, a duplicate replacing a legacy sitemap URL and a Japanese brand edit in the built page. The new gate is wired into staging. Only `bash -n` was run on that staging script; no Tencent execution.
- Original-release comparison on built files: all 50 English page bodies were retained when excluding the intended language switch and domain rewrite, all 46 legacy URL paths were preserved in order, and `assets/site.js` remained byte-identical.
- Headless Chromium 158.0.8127.0 loaded 70 cases (35 pages at 390×844 and 1440×900) from isolated built files over HTTP. No measured document-level horizontal overflow, missing local loaded images or missing H1. All 16 tested language-navigation round trips on `/rfq` and `/heavy-plate` passed; localized RFQ still hands off to the English form without submitting. This is not visual design or accessibility certification and does not establish native Safari or real mobile-network behavior.
- The gate checks structural metadata and catalog anchors, not the quality of every translation, accuracy of procurement claims, or search-engine indexing. [Google localized versions guidance](https://developers.google.com/search/docs/specialty/international/localized-versions) gives the reciprocity requirements.

Rerun against the same isolated candidate artifact:

```sh
python3 scripts/build-site-locales.py build /path/to/fresh-copied-output
python3 scripts/growth-locale-gate.py /path/to/fresh-copied-output
python3 scripts/test-growth-locale-gate.py /path/to/fresh-copied-output
python3 scripts/test-growth-locales-browser.py /path/to/fresh-copied-output locale-browser-qa.json --candidate-commit <source-sha> --browser /path/to/chromium
```

Evidence: [structured gate](locale-gate-results.json), [browser checks](locale-browser-qa.json), [English baseline comparison](locale-original-parity.json). Before cutover, confirm ICP and external HTTPS from the formerly failing paths, validate production-host redirects and the RFQ allowlist, and obtain release approval.
