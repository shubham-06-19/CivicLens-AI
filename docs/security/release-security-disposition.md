# CL-D05-027C release decisions

| Target | Decision | Boundary |
| --- | --- | --- |
| Public source | Hold publication | Rotate provider credentials previously shared outside the project. Review screenshot and source redistribution rights and the final tracked tree. Never include caches, user data or .env. |
| Authenticated local Compose | LOCAL_RELEASE_SECURITY_READY | Trusted single host, generated credentials, supervised review, visual overlay excluded. Private Qwen was also tested. |
| Internet-facing service | Unsupported | No ingress TLS, production identity deployment, enforcement of outbound network policy, complete image audit or public capacity assurance. Do not forward local ports. |

## Operate locally

Run `scripts/setup/bootstrap-local.sh` and `docker compose up --build -d --wait`. Bootstrap creates local credentials in the ignored .env and an empty Roads directory. Use the local analyst and viewer accounts only on the trusted host. Visit http://localhost:5173 with Keycloak on localhost:8180. Only IPv4 loopback ports are published. Preserve volumes with `docker compose down` without volume removal. Never run integration database cleanup against the working database.

[Model instructions](../deployment/intelligence-models.md) cover optional authenticated Qwen and the separate evaluation-only visual overlay. Without model files the base path uses deterministic intelligence and supervised reviews. Offline review needs previously authorized local data. Bootstrap does not supply observations. Heat and Flood need their local input files. Mapillary live requests require an owner token. Water and atmospheric live analysis need approved HTTPS access. Use only the shared [provider policy](provider-url-security.md). The Docker bridge permits egress. Enforce DNS and destination controls at the host or gateway before broader use. No deployment-level egress claim is made.

## Disposition

- **Remediated and verified** — Coordinated Jackson, FastAPI and Starlette upgrades cleared their OSV matches. Additional same-line server patches reduced newly identified matches. See the [actual inventory](runtime-dependency-inventory.md).
- **Not applicable to the current API** — The remaining Spring 6.2.19 matches are [escaped field error HTML rendering](https://osv.dev/vulnerability/GHSA-549f-4rpc-3rw9), [SSE view fragments](https://osv.dev/vulnerability/GHSA-j9f9-w8pj-32f8) and [implicit XSLT views](https://osv.dev/vulnerability/GHSA-pc63-qcmh-9cmg). Backend source inspection found no such views, field-error rendering or event streams. React serves the interface separately and consumes JSON. Reopen before adding these features. The libraries still match the advisories.
- **Excluded from the default runtime** — Verified no pip, pytest, setuptools, Torch or Transformers in the serving processor. No pip in the rebuilt Qwen bridge. Test tools stay in the test target. The visual overlay still has six Transformers and three setuptools advisory groups. Keep disabled for release. Configurations as well as weights must come from trusted pinned repositories. Do not use historical standalone domain Dockerfiles for release.
- **Residual risk** — OS package coverage is incomplete because Scout requires sign-in. No formal accessibility assessment. NetCDF emits a NumPy size warning despite passing parser fixtures. An idle restart preserved persisted evidence. Active Python work and duplicate suppression are process-local. The backend remains authoritative for leases and recovery. Native operations may outlive cancellation.
- **Resource policy** — The private API caps execution JSON at 2 MiB, separate from stored photo uploads. At most 256 entries including queued and retained results are admitted per process. Replays are checked before capacity rejection. Queue time counts against the execution timeout. Results expire one hour after completion, matching the backend job horizon. Database findings and files are independent. A full cache returns 503. Use one processor worker with one execution slot.
