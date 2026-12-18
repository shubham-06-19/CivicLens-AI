# Engineering decisions and corrections

| Observation | Response | Evidence and remaining limit |
| --- | --- | --- |
| SAR provider metadata was available but asset signing returned 404 | Switched to authenticated ISRO EOS-04 access | [ISRO acquisition](../../evidence/CL-D01-003F-02-ISRO.md). Provider access remains controlled. |
| June 16 and June 25 SAR incidence means differed by 10.7313 degrees | Searched repeat-cycle candidates and selected May 22 with stronger geometry support | [Geometry](../../evidence/CL-D01-003F-02-GEOMETRY.md). Relative orbit remains unavailable. |
| Float32 reflectance residual was -7.450580596923828e-09 | Used a justified 1e-7 absolute test tolerance | [Water](../../evidence/CL-D01-003D.md). No general accuracy claim follows. |
| Invalid corrected reflectance distorted NDWI | Excluded invalid bands and near-zero denominators using float64 | [Reliability](../../evidence/CL-D04-022.md). Coverage fell substantially in the tested AOI. |
| Flood reference dates and products disagreed | Retained exploratory status and withheld independent accuracy claims | [Reference assessment](../../evidence/CL-D01-003F-04B.md) |
| Unsupported questions and low coverage could imply certainty | Bound claims to findings and abstain on insufficient evidence | [Intelligence](../../evidence/CL-D04-023.md) |
| Host Java and build tooling differed from the proposal | Adopted Java 25 and Maven with container runtimes | [Foundation](../../evidence/CL-D01-006D.md) |
| ARM64 host needed PostGIS AMD64 emulation | Used the specified platform and verified real migrations | [Independent install](../../evidence/CL-D06-029B.md) |
| Independent tracks needed shared contracts | Allocated ownership, merged branches and verified integrated jobs | [Freeze](../../evidence/CL-D01-005C.md), [integration](../../evidence/CL-D03-019.md) |
| Keycloak rejected callback URI | Registered exact callback origins and preserved PKCE | [OIDC correction](../../evidence/CL-D02-011-R2.md) |
| Technical screens obscured review tasks | Designed map-first navigation and progressive disclosure | [UX design](../../evidence/CL-D04-024.md), [acceptance](../../evidence/CL-D04-026.md) |
| Dependency findings and provider risks remained | Remediated bounded issues and restricted local deployment | [Security disposition](../../docs/security/release-security-disposition.md) |
| Model and processor resource demands were uncertain | Sampled local memory and retained residual risk | [Benchmark](../../docs/testing/performance-benchmark.md) |
| Evaluators lacked reproducible observations | Added a resumable attributed-photo loader and verified fresh extraction | [Loader](../../evidence/CL-D06-029A.md), [install](../../evidence/CL-D06-029B.md) |
