# LinkedIn review and approval boundary

Use scripts/growth-linkedin-review.py to build a local draft review record. It produces APPROVAL_REQUIRED and execute=false only. It does not upload, inspect LinkedIn credentials, schedule a post, request permissions, or make an HTTP call. The submitted asset descriptor is not byte-verified. PDF descriptor policy limits to 100 MB and 300 pages; JPEG/PNG 20 MB is a stricter local policy, not a claim about the LinkedIn limit.

Keep organization and member OAuth scopes and approvals separate. Organization posting permission does not imply media uploading permission. In particular, do not admit an organization content administrator solely on the basis of that role for upload; confirm the exact required role at execution time. A personal write scope alone is not proof of versioned Images API readback permission. For any eventual upload, verify author-bound ownership, authorized scopes and media AVAILABLE state. Bind approval to the exact reviewed author, copy, sources and verified attachment hash. Respect official version support. On ambiguous timeout, reconcile before reattempting; never post from the offline review tool.

Official references:
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api
