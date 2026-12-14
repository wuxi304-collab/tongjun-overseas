# Rollback

This commit is non-production: revert the candidate commit or stop using its read-only audit. For a future site cutover, record prior source SHA, active symlink, previous Nginx config and checksums. Abort on host/TLS/health mismatches. Restore resolved previous target and backed-up config atomically; test Nginx before reload, then verify canonical, localized routes and RFQ GET. Never modify production business DB as part of web rollback. Rehearsal NOT TESTED.
