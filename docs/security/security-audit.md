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
