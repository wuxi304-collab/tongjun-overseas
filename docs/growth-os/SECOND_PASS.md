# Growth OS second engineering pass
Dated 2026-12-14. Six GPT-6.3 Astra subagents ran in parallel, with the root integrating. The first pass is not relabelled.

- G0/G9 isolated release rehearsal: rebuild the exact production-source commit and layer the multilingual candidate. Create a local archive, switch an atomic symlink to the candidate, inject one missing resource in the disposable copy, roll back, restore the archive to a new path, and compare all relative file hashes and five HTTP responses. Production restore and Tencent/Nginx, TLS, data backups and regional rollout remain NOT TESTED.
- G2 added ATI and Alleima product-specific references. 904L ATI lists ASTM A240 and ASME SB-625 for its plate scope, not SA-240. The 347H record is a seamless tube reference, not plate or dual certification. Standard edition and applicability on orders require verification.
- G4 LinkedIn offline text/media draft inspection only. OAuth, organization roles, real media, posting and readback are BLOCKED, not emulated.
- G5 first web-results sample is a separate surface, not consumer AI search or proof of index coverage; it must not be fed into consumer citation rates.
- Production continues NO-GO. No public cutover, external publication, spending, CRM or production DB write.

## Public regional availability
Globalping sampled the public apex over HTTPS HEAD. Provider metadata placed a probe in each of 11 target countries. Shenzhen returned 200 with trusted Let's Encrypt TLS; all ten other requested countries returned ECONNRESET without an HTTP response. On a separate www sample, Shenzhen returned 308 with trusted TLS, while Guilin China Unicom reset against the same resolved address. Four extra submissions (US/JP/DE cases) timed out at the measurement API, so are not counted as site failures. This is strong evidence of a path-dependent issue, not proof of ICP, firewall, carrier, or certificate cause. Prioritize inspecting Tencent entry rules and same-time source/edge evidence rather than publishing. [Measurement API](https://github.com/jsdelivr/globalping/blob/master/public/v1/spec.yaml)
