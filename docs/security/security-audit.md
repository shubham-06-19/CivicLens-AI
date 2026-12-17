# Security audit — CL-D05-027

## Controls inspected

OIDC uses authorization code with PKCE and a fixed callback. Spring validates
issuer, audience and token timestamps and maps an allowlist of roles. The API
uses bearer tokens and now explicitly uses stateless sessions. CSRF is disabled
for this bearer-only API. No permissive CORS configuration was found. Processor
execution uses token introspection and verifies issuer, audience and client.
Callbacks use a constant-time shared-secret comparison. Secrets come from local
configuration.

AOI, finding, evidence, artifact and report access use owner or explicit role
checks. SQL uses bound parameters in inspected repositories. React renders
untrusted text through normal escaping. Uploads are bounded and normalized;
artifact paths are confined to the storage root. Provider image redirects have
host checks. The atmospheric catalogue currently accepts HTTPS asset links
without a host allowlist, and its downloader follows redirects. Water raster
references rely on the trusted catalogue and GDAL URL handling.

## Findings

| Severity | Component and evidence | Remediation and verification | Residual risk |
| --- | --- | --- | --- |
| Critical advisory matches | Pillow image decoding, OSV matches in dependency audit | Pin Pillow 13.0.0, verify processor build and tests | Review remaining advisories and verify deployed version before release |
| High | Provider asset URL trust in atmosphere and water, source inspection | Require provider host allowlists and redirect checks before public deployment | SSRF exposure if catalogue metadata is compromised |
| Medium | Processor execution result dictionaries retain completed jobs | Bound concurrent execution with semaphore; add result expiry and admission limits | Long-running public deployments can exhaust memory |
| Low | Processor exception handler used incorrect JSONResponse arguments | Correct response construction | Verify through processor regression suite |

These findings include source review and advisory matches. Exploitability has
not been demonstrated. No external systems were probed. Public release remains
blocked pending the high severity items and dependency triage.

## CL-D05-027B disposition

| Finding | Severity | Applicability | Remediation | Verification | Residual risk | Release |
| --- | --- | --- | --- | --- | --- | --- |
| Provider URL trust | High | Six production adapters | [Pinned connections and bounded reads](provider-url-security.md) | 24 provider tests and live Earth Search window | PAL unavailable, signed and CDN paths need live acceptance and egress controls | Hold live rollout |
| Pillow advisories | Critical | Image input | 13.0.0 retained | PyPI, container inventory, processor tests and OSV | Future advisories | Closed for matching IDs |
| Logging and JWT | High priority | Server dependencies | Update three managed versions | Packaged JAR, Maven and OSV | Redeploy candidate | Closed in source for matching IDs |
| Remaining advisories | High priority | JSON processing, internal API, model and tool packages | [Per-package review](dependency-advisory-disposition.md) | 115 advisory IDs across eight packages | Input parsing and resource exhaustion require further review | Block |
| Execution retention | Medium | Long-lived processor | Existing concurrency cap | Source inspection | Completed results still need expiry | Limit deployment |
| Accessibility | Medium | Authenticated navigation | Extend browser checks | 33 automated scans | Manual assistive technology checks pending | Partial |

## 027C follow-up

[Local release boundaries](release-security-disposition.md) supersede the earlier blanket hold for authenticated local use only. Public deployment and repository publication remain separate decisions.
