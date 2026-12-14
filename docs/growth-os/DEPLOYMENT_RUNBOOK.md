# Runbook

From the isolated candidate checkout, run `python scripts/growth-website-audit.py --mode production --output <file>` and analogously `--mode candidate` for the existing loopback preview. Inspect status and findings; this first script does not claim to prove indexed coverage or complete accessibility. Do not copy its snapshot or this repository over production.

Before release: verify ICP approval, verify origins and cert, re-stage the chosen Git commit on an inactive path; capture current Nginx config/release symlink and test restore in isolation. Review production switch separately. No external subscriptions, service installs, or authorization happened here.

## Public entry gate: 2026-12-14 evening

[Eight public HEAD results](tencent-entry-recheck-20261214-evening.json) confirm HOLD: Shenzhen apex HTTPS returned 200 and www still redirected to apex, while both Los Angeles HTTPS hostnames reset. One Shenzhen www HTTP sample timed out. All probes resolved the same IPv4; this does not establish the cause or prove a filing block. Do not switch hosts on this evidence. After the console confirms the domain's approval, re-run both schemes with the same probe networks and the affected China mobile connection; then verify both TLS hostnames, one-way www redirect, and the approved www RFQ origin in isolation before requesting deployment approval. No production activity resulted from the check.
