# Implementation readiness checklist — CL-D01-005B

## Gate before parallel domains

- [ ] Confirm identity provider, role matrix, tenant/scope model and account lifecycle.
- [ ] Freeze OpenAPI and processor envelope versions; add generated contract tests.
- [ ] Choose exact Java/Spring/Gradle and Python/ASGI pins; prove clean ARM64 builds.
- [ ] Confirm Postgres/PostGIS image major, Flyway edition/version, database extensions and migration owner.
- [ ] Approve retention/deletion, license enforcement, PII policy, local-volume backup and restore.
- [ ] Baseline CPU/memory and set concurrency/quotas from measurements.

## Dependency-ordered implementation

1. **Repo foundation:** wrapper/lockfiles, format/lint/test conventions, CODEOWNERS, CI required checks. Foundation owner.
2. **Backend foundation:** Spring app, auth filters/policies, error/correlation model, module dependency checks. Depends on step 1.
3. **DB foundation:** PostGIS Compose, Flyway core schema, AOI and migration smoke tests. Foundation plus DB owner; parallel to backend skeleton after conventions.
4. **Artifact/audit/provenance:** FS adapter, path/size/checksum validation, audit/event contracts. Depends on DB tables and security decisions.
5. **Durable jobs:** outbox, SKIP LOCKED claims, lease/heartbeat, retry/cancel/recovery integration tests. Depends on DB and processor contract.
6. **Python foundation:** FastAPI internal endpoints, envelope validation, CPU resource/time limit, artifact adapter, deterministic tests. Parallel to backend steps after contract freeze.
7. **Frontend foundation:** React shell, auth client, typed API client, job polling, MapLibre layer abstraction. Parallel after OpenAPI freeze.
8. **Vertical slice:** Water only: AOI → authorized submission → durable job → existing validated deterministic processing adapter → finding/provenance → map/report. End-to-end and license gates.
9. **Domain sessions:** three concurrent Codex worktrees, each assigned non-overlapping modules/routes/processors/migration bands. Integrate sequentially via contract and full CI gates.

No work in this checklist is claimed implemented. Entry criteria for domain parallelism: steps 1–5 interfaces frozen, ownership/contract tests pass, and shared-file owner named. Parallel ownership details are in `parallel-development.md`.
