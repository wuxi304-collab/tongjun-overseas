# Runbook

From the isolated candidate checkout, run `python scripts/growth-website-audit.py --mode production --output <file>` and analogously `--mode candidate` for the existing loopback preview. Inspect status and findings; this first script does not claim to prove indexed coverage or complete accessibility. Do not copy its snapshot or this repository over production.

Before release: verify ICP approval, verify origins and cert, re-stage the chosen Git commit on an inactive path; capture current Nginx config/release symlink and test restore in isolation. Review production switch separately. No external subscriptions, service installs, or authorization happened here.
