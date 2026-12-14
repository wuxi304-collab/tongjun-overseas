# Tencent entry investigation (read-only)
Observed: one HTTPS endpoint and route do not establish Internet-wide availability. Shenzhen verified certificate and received 200 (apex) or 308 (www); a Guilin probe and the 10 first overseas probes did not receive HTTP status. Tencent documents that a mainland unfiled site can be blocked over HTTPS; this does not assign the observed resets to ICP automatically. [Official rule](https://cloud.tencent.com/document/api/243/18907).

## Evidence to correlate
1. Confirm ICP case for the specific domain, current handling stage, and domain-block notices in the authenticated console; existing records for other domains do not count.
2. Capture existing Lighthouse policy around port TCP/443 and any explicit source restrictions; inspect existing Nginx log directives and statuses for this virtual host. Never print keys, cookies, or whole logs. Read only the minimum evidence needed.
3. Compare a fresh public-node test (same hostname, method and country/ASN, recorded UTC and provider result ID) against a successful control in the same minute. Where authorized and already available, use origin arrival evidence to distinguish SYN/ClientHello reaching the server from a completed request. An empty Nginx access log alone proves neither that TLS packets did not arrive nor who reset them.
4. Correlate provider-side applicable interception and flow records. Record policy match, time, direction and affected route; requests from a single geo node are not nationwide outcomes. Escalate evidence for Tencent support only after the owner approves the communication.
5. Do not change DNS, TLS, port/firewall, routing, or cut over the multilingual candidate as a diagnostic. If filing is approved, verify both public hostnames from multiple independent routes before any cutover.

No production action is authorized by this runbook. The Activity retains actual status.
