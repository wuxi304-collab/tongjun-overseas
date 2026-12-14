# R15.26 multilingual / www candidate

Base release: 652ac28f6ef36dad5821694a76f6ca401ee1bb5b (Tencent Lighthouse).
- Keeps all 50 original HTML pages and 46 site map routes; adds 28 rendered HTML pages under /zh/, /ko/, /ja/, /de/.
- Localizes seven commercial pages per language. Technical library, terms/privacy and live RFQ form remain English and are explicitly labelled when linked.
- Keeps the inquiry transport/JavaScript unchanged. The local-language RFQ pages link to the original form and a direct contact email.
- When applied, server config must reverse the existing apex/www HTTPS redirect, preserving the incoming path and query and leaving the ACME, TLS, API and security blocks unchanged. All canonical and sitemap URLs in the candidate use www.
- Stage via deploy/tencent/stage-site-locales.sh in a separate release directory. It never changes current, Nginx, DNS or the API service.
- Activation requires ICP approval for exoticalloycn.com, a check that the production RFQ permitted origins includes www, and a backed-up Nginx config and current link. Test config and source before switching. Verify apex → www (including query and localized paths), www 200, independent TLS validation, both sitemaps, static asset delivery, and RFQ health without submitting an inquiry. Restore both config/current on failure.
- Current status: candidate. Do not treat this as a completed public release.
