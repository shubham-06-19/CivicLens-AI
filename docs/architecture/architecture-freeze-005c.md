# CL-D01-005C — Architecture and contract freeze

**State: ARCHITECTURE_FROZEN for parallel foundation implementation.** This record freezes contract decisions over the approved CL-D01-005A HLD and CL-D01-005B detailed design. It is not application implementation. It resolves immediate track coordination; version patch pins and external identity issuer are recorded as implementation inputs/risks below.

## Consistency review

Inspected commits `abc952a389b0faf3fe49cf3529a3f33f6358ebf0` and `6f1b157481194ebb41f1f94ae0d6a8a7990de0da`, including HLD, module matrix, PostGIS logical model, OpenAPI 3.1 and processing/job contracts. No blocking contradiction found: Spring is business/job owner; Python computes; local FS is artifact adapter; public API is `/api/v1`; processor API remains private. Database design and API schemas are proposals, not migration/API code. HLD's coarse migration sequence is refined by 005B's owner bands; this freeze adopts the bands below. `Problem` uses RFC 9457 `application/problem+json` plus stable `code`, `correlationId`, and `retryable` extensions. Processor accepts execution envelopes asynchronously; results are fenced by execution ID and lease epoch.

## Frozen decisions

| Concern | Frozen contract |
|---|---|
| Runtime baseline | Java 21 LTS, Spring Boot 3.5 line, Gradle 8.14 wrapper line; Python 3.12, FastAPI/Pydantic pinned together; Node 24 LTS, React 19, TypeScript 5.x. Exact patch versions go in lockfiles/wrapper during foundation setup and must pass clean ARM64 CI. PostgreSQL 17 + matching PostGIS 3.x image baseline; Flyway Java API compatible with selected PG driver. These are selected baselines, not compatibility test results. |
| Auth | OIDC JWT bearer authentication; Spring validates issuer, audience, signature, expiry. Roles: viewer, analyst, reviewer, admin; authorize per AOI/resource. Issuer URL/client registration remains deployment config, not a code boundary blocker. Processor service uses private-network service identity with short-lived audience-bound credential; no provider secrets in job payloads. |
| Database ownership | One Flyway migrator/registry. Core owns V001–V003. Domain reservation bands: Water 100–109, Flood 110–119, Heat 120–129, Nutrition 130–139, Roads 140–149, Intelligence 150–159, Sanitation 160–169, Education 170–179, Development 180–189. Never edit another owner’s schema/migration; no cross-domain FKs to internals. |
| Job protocol | State set as OpenAPI: QUEUED, RUNNING, RETRY_WAIT, SUCCEEDED, FAILED, CANCEL_REQUESTED, CANCELLED. `FOR UPDATE SKIP LOCKED`, short claim txn, attempt/lease epoch fencing, max 3 attempts, transient-only capped exponential retry+jitter, stable request hash and scoped Idempotency-Key. Cancellation cooperative; stale worker cannot publish. |
| Backend↔processor | Private HTTP/JSON control contract, versioned execution envelope; Spring owns job and authorization, Python accepts async execution and returns result with same executionId, artifact refs/checksums, provenance and safe error. Processor control port 8000; Spring 8080. No long synchronous analysis. |
| Artifact paths | Storage port only. Local root `/var/lib/civiclens/artifacts`; opaque key `<scope>/<domain>/<yyyy>/<uuid>/<safe-name>`. Server canonicalizes paths; temp sibling write, size/hash validation, atomic rename then metadata commit. Spring owns artifact metadata/ACL; Python writes only through scoped adapter/staging API. |
| Errors | RFC 9457 body, media type `application/problem+json`; required `type,title,status,code,correlationId,retryable`; detail safe/redacted. Correlation ID accepted/generate and propagated. |
| Ports | Browser dev 5173, API 8080, private processor 8000, Postgres 5432 (Compose internal; do not publish DB in shared deployment). Compose/root build/CI/lockfiles assigned to Integration track. |

## Frozen contract locations

- Public browser/API schemas and routes: `docs/api/openapi-v1.yaml` (`/api/v1`).
- Persistence entities, constraints, indexes and Flyway bands: `docs/architecture/detailed-design.md` section “Logical database design”. No DDL is implied.
- Processor execution/result contract, timeouts and idempotency: `docs/architecture/detailed-design.md` sections “API contract outline” and “Durable PostgreSQL job lifecycle”.
- Job state behavior: same detailed-design job section plus OpenAPI `Job.state`.
- Domain/public dependency rules: `docs/architecture/system-hld.md`, `docs/architecture/detailed-design.md`, `docs/architecture/parallel-development.md`.
- Storage/security/error conventions: `docs/architecture/detailed-design.md`.
- Deployment ports/topology: `docs/architecture/deployment-and-data-flow.md` and this freeze.

## Track ownership and no-touch boundaries

| Track | Exclusive directories/files | Must not concurrently edit | Acceptance and contract tests |
|---|---|---|---|
| A — Spring/DB/auth/jobs/evidence | `backend/**`, `database/migrations/**`, `database/seeds/**` | root Gradle settings/wrapper, Compose, `.github/**`, OpenAPI/frozen contracts, shared root config; domain sessions cannot edit other domain packages/schema | compile/unit; architecture no-cycle test; auth/AOI scope tests; Flyway/PostGIS integration; idempotency, concurrent claim, retry/cancel/lease recovery tests; API conforms to OpenAPI |
| B — Python processing foundation | `processor/**` | root Python lock/project config, Compose, `.github/**`, OpenAPI/frozen contracts, shared artifact volumes/config | type/lint/unit; envelope schema contract tests; deterministic existing algorithm regressions; checksum/path/size/error handling; CPU timeout and graceful shutdown tests |
| C — React/TypeScript shell | `frontend/**` | root package manifests/lock, Compose, `.github/**`, OpenAPI/frozen contracts, shared root config | typecheck/lint/unit/build; generated-client/schema checks against OpenAPI; route ownership; auth/API error/job polling tests; MapLibre smoke test |
| Integration — separate task | root `settings.gradle*`, Gradle wrapper/build logic; root `pyproject.toml`/lockfiles; root `package.json`/lock; `docker-compose*`; `infrastructure/**`; `.github/**`; shared environment example and CI | owns integration files and resolves cross-track changes; never changes domain rules without domain owner review | clean ARM64 Compose start; health/dependency checks; migrations; end-to-end Water vertical slice; all track checks |

Track A owns core migration registry; integration owner allocates sequences. Track B/C do not edit shared configuration. All tracks use separate worktrees and `codex/<task>-<track>` branches; freeze contracts first, merge integration files separately, then merge A/B/C sequentially with full CI after each merge. Changes to frozen contracts require a review update and contract version bump before dependent work proceeds.

## Nonblocking risks

Exact patch pins/native ARM64 wheel compatibility, OIDC issuer/client provisioning, PostGIS image digest, filesystem backup/retention, performance targets, lease tuning, and test tooling are not empirically verified. The selected baselines remove design ambiguity but require implementation CI validation. Detailed DDL/OpenAPI extensions may evolve only by versioned review. Do not gate track startup on these deployment-specific values.

## CL-D01-006D authorized integration amendments

The integration task owner authorized Java 25/Maven instead of Java 21/Gradle, Python 3.12.9, Node 24, PostgreSQL 17/PostGIS 3.5, and local Docker Compose. This amendment changes the executable runtime baseline, not the business/API/domain boundaries above. On the ARM64 local host only the PostGIS service uses `linux/amd64` emulation. Backend remains Spring modular monolith with Flyway; processor remains private FastAPI; browser API remains `/api/v1`; storage remains local-volume behind the artifact port. Local OIDC uses Keycloak with browser PKCE; the separate direct-grant test client exists only in the imported development realm. The processor receives a short-lived client-credentials token with the `civiclens-processor` audience; backend user tokens require issuer, `civiclens-api` audience, and role claims. Runtime versions and local OIDC bootstrap are implementation choices authorized for integration; production identity provisioning and deployment hardening remain open.
