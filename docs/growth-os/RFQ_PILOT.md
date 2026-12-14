# RFQ → pending lead | isolated pilot

**Pilot PASS; G6 remains PARTIAL. Real SSW CRM: NOT_CONNECTED. Production: NO-GO.**

The built Japanese RFQ entry now carries `source=locale-ja` into the existing English form (the other three localized pages use their corresponding locale). A real Chromium browser filled the built form with synthetic business fields, submitted to the local pilot and reached the original confirmation page. Grade, standard, dimensions, quantity, application and inspection/certificate notes made it to SQLite intact.

The isolated intake runs only from the loopback test harness. Production `api/rfq.js`, the deployed HTTP server, mailbox routes, database and CRM are not changed or called. Browser requests outside the fixture origin are blocked; the SQLite file is private and removed by the test harness. No mail transport is imported by the pilot. The RFQ production unit/adapter regression runs use their existing test settings, not live delivery.

| Pilot behavior | Boundary |
| --- | --- |
| Contact missing/invalid: reject. Missing country, grade, size, qty or application: preserve as `NEEDS_DETAILS`. | The current public English form still requires its original fields. Incomplete handling is proven through the isolated intake, not by bypassing public form requirements. |
| Complete: `PENDING_REVIEW`; no quotes, orders, outbound replies or customer records are created. | The local pilot only writes a synthetic temporary review record. |
| Same commercial fields replay: same record ID for 24 hours, including concurrent requests; changed quantity creates a new record. | Pilot heuristic, not a production uniqueness rule. A verified immutable submission ID and scoped idempotency key are required for SSW ingestion. A source tag is analytics context, not confirmed buyer location, identity or authorization. |
| Intake write and audit commit together; injected audit write failure rolls back, making retry safe. | Existing public website delivery and public recovery contracts are unchanged. |
| Attachments, consent capture/versioning, production credentials, real CRM and customer merges: not exercised. | Existing form's browser-side consent check remains in place; the pilot does not claim durable consent evidence. External customer data and production rollout require explicit authorization. |

Rerun from an isolated output built from a fresh, exact historical `652ac28` baseline: copy `_prod`, apply the locale overlay, then run `RFQ_TEST_CHROMIUM=/path/to/chromium node scripts/test-growth-rfq-pilot.cjs /path/to/overlay result.json`. Requires Node with `node:sqlite` and Python Playwright. No dependency added to either app. [Actual run results](rfq-pilot-results.json).

Next: inspect the current SSW mainline and connect its existing authorized draft-import boundary in a separate test DB. Before production, use a durable, explicitly authorized delivery queue and source IDs, with access, retention, consent and retry policy. Never repurpose the website's body-free delivery ledger as a complete commercial record.
