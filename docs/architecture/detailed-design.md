# CL-D01-005B Detailed Technical Design

Status: proposed design only. No code, schema, migrations or API controllers are implemented here. Requirements remain governed by the canonical functional and non-functional catalogs.

## Module boundaries and ownership

| Module | Package / schema owner | Public use cases | Owned records | Permitted dependencies |
|---|---|---|---|---|
| Water | `backend/domains/water`, `processor/app/domains/water`, `water` | submit/query water analysis | observations, water-analysis revisions | common AOI/job/artifact/provenance ports |
| Flood | matching `flood` packages/schema | submit/query flood analysis | event and extent revisions | common ports; public Water query contract only |
| Heat | matching `heat` packages/schema | submit/query heat analysis | thermal analysis revisions | common ports |
| Nutrition | matching `nutrition` packages/schema | submit/query food evidence | food assessment revisions | common identity/artifact ports |
| Roads | matching `roads` packages/schema | submit/query road evidence | road observations/assessments | common acquisition/job/artifact ports |
| Intelligence | matching `intelligence` packages/schema | grounded answer request | answer and citation records | explicit public finding/evidence read contracts |
| Sanitation | matching `sanitation` packages/schema | submit/query assessment | sanitation assessment revisions | common ports |
| Education | matching `education` packages/schema | submit/query facility assessment | facility assessment revisions | common ports |
| Development | matching `development` packages/schema | submit/query progress evidence | project/progress revisions | common ports |

Each module exposes an application facade and versioned DTOs; entities, repositories and domain services are package-private. Modules depend on common interfaces, never another module's internals or tables. Cross-domain reads use authorized public query contracts; no cross-module repository access or distributed transaction. Architecture tests enforce acyclic package dependencies. Domain transaction covers only its aggregate and outbox.

Shared packages own generic authentication hooks, AOI, jobs, artifact/provenance, audit, reporting, errors and telemetry. Python owns computation, not business persistence. `processor/app/core` supplies execution envelope, artifact IO, health and safe failure mapping. Spring owns authorization, business workflow, job state and publication. Frontend routes/features are owned by corresponding domain team; shell, maps, API client and design system are foundation-owned.

Findings are immutable revisions containing source observation/date, license/attribution, AOI, valid coverage, algorithm/model ID+version, parameters, uncertainty, exploratory/validated status, limitations and evidence refs. Unknown inputs remain unknown. DINOv2 is an embedding model, not a civic classifier; Flood/Heat remain exploratory. Intelligence only summarizes authorized cited findings and abstains on missing/contradictory evidence.

## Logical database design

PostgreSQL/PostGIS; UUID primary keys, UTC `timestamptz`, constrained enums/checks, `jsonb` only for versioned extensible parameters, and geospatial boundaries as `geometry(MultiPolygon,4326)`. Raster/vector files remain in artifact storage, not database blobs. Mutable rows carry `created_at`, `updated_at`, `created_by`, `updated_by`, `version`; audit/evidence are append-only.

```mermaid
erDiagram
 APP_USER ||--o{ AREA_OF_INTEREST : owns
 AREA_OF_INTEREST ||--o{ ANALYSIS_JOB : scopes
 ANALYSIS_JOB ||--o{ ANALYSIS_EXECUTION : attempts
 ANALYSIS_JOB ||--o{ FINDING : produces
 FINDING ||--o{ EVIDENCE_RECORD : cites
 ARTIFACT ||--o{ EVIDENCE_RECORD : stores
 SOURCE_OBSERVATION ||--o{ EVIDENCE_RECORD : supports
 ANALYSIS_JOB ||--o{ AUDIT_EVENT : audited
```

| Table/schema | Columns and constraints | Indexes/ownership |
|---|---|---|
| `core.app_user` | `id uuid PK`, `issuer`, `subject`, `display_name`; unique issuer+subject | issuer/subject; no local password until identity decision |
| `core.area_of_interest` | `id uuid PK`, `name`, `boundary geometry(MultiPolygon,4326) NOT NULL`, `created_by` | GiST boundary; valid/nonempty/SRID check |
| `core.artifact` | `id uuid PK`, unique `storage_key`, `sha256 char(64)`, `byte_size bigint CHECK >=0`, `media_type`, `domain`, `retention_until`, timestamps | checksum/domain/time btree; opaque key |
| `core.source_observation` | `id uuid PK`, `provider`, `source_id`, `observed_at timestamptz`, `license_id`, `attribution`, `metadata jsonb` | unique provider+source ID where semantics permit; provider/date |
| `core.analysis_job` | `id uuid PK`, `domain`, `operation`, `state`, `idempotency_key`, `request_hash`, `attempt`, `max_attempts`, `available_at`, `lease_owner`, `lease_until`, `heartbeat_at`, `cancel_requested_at`, `deadline_at`, `progress smallint`, `input jsonb`, `error_code`, `correlation_id` | unique scope+idempotency key; partial claim index for queued/retry rows; stale lease index |
| `core.analysis_execution` | `id uuid PK`, `job_id FK`, `attempt`, `worker_id`, start/end, status, runtime/model metadata jsonb, safe error | unique job+attempt; job/time |
| `core.finding` | `id uuid PK`, `job_id FK`, domain/type/status, `geometry(Geometry,4326)`, properties jsonb, valid coverage, uncertainty jsonb, algorithm/model version, supersedes FK | GiST geometry; coverage [0,1]; immutable revisions |
| `core.evidence_record` | `id uuid PK`, finding FK, artifact/source FK nullable, kind, checksum, details jsonb, created_at | finding/time and checksum; require artifact or source ref |
| `core.audit_event` | id, actor, action, resource type/id, correlation ID, occurrence time, redacted metadata | actor/time, resource/time; append-only |
| `<domain>.<aggregate>` | domain-owned UUID PK, shared public IDs, domain fields, audit/version columns | domain owner allocates additional indexes; no foreign keys to another domain's internals |

Single central Flyway allocator: V001 identity/AOI, V002 artifact/provenance, V003 jobs/audit, then reserved domain bands V100 Water, V110 Flood, V120 Heat, V130 Nutrition, V140 Roads, V150 Intelligence, V160 Sanitation, V170 Education, V180 Development. Confirm registry before assignment; never renumber applied migrations. Retention, cascade/erasure and legal-hold policy need product/security approval. No migrations are executed by this task.

## API contract outline

Public JSON API is `/api/v1`; OpenAPI artifact is `docs/api/openapi-v1.yaml`. Authenticated endpoints enforce AOI/resource scope. Cursor pagination uses opaque cursor, limit 1–100. Accept/generate `X-Correlation-ID`. Submission requires `Idempotency-Key`; same key+same canonical request returns existing job, different hash returns 409. Errors follow RFC 9457 shape with stable `code`, `correlationId`, `retryable`, safe detail. 401 unauthenticated, 403 unauthorized, 404 hidden resource, 409 idempotency/state conflict, 413 size limit, 422 validation, 429 quota, 503 dependency unavailable.

| Method/path | Contract / validation |
|---|---|
| POST `/api/v1/areas` | GeoJSON Polygon/MultiPolygon WGS84; valid geometry, bounded area/vertices |
| POST `/api/v1/{domain}/analyses` | area, source refs and versioned params; 202 job resource, enqueue target under 1 s (proposed) |
| GET `/api/v1/jobs/{id}` | state/progress/attempt/timestamps/safe error/result links |
| POST `/api/v1/jobs/{id}/cancellation` | durable cancellation request; terminal job gives 409 |
| GET `/api/v1/findings/{id}` | result, units, coverage, uncertainty, provenance, status |
| GET `/api/v1/areas/{id}/findings?bbox&from&to&cursor&limit` | bounded GeoJSON spatial/time query |
| GET `/api/v1/evidence/{id}` | authorized evidence metadata |
| GET `/api/v1/artifacts/{id}/content` | authorized stream, type/length/checksum; safe range support only |
| GET `/api/v1/reports/{id}` | async report job/result |

Browser requests only enqueue; no long-running synchronous analysis. Representative body `{"areaId":"uuid","sourceObservationIds":["uuid"],"parameters":{"threshold":0.0},"parameterVersion":"water-v1"}`. 202 body `{"jobId":"uuid","state":"QUEUED","statusUrl":"/api/v1/jobs/uuid","correlationId":"..."}`.

Internal processor API (private network): Spring sends execution ID, job ID, domain/operation, contract version, input artifact refs+hashes, source metadata, bounded params and deadline; secrets are excluded. Python accepts execution asynchronously and returns result via authenticated callback/claim protocol with execution ID, artifact refs/checksums, output schema, coverage, uncertainty, algorithm/model/runtime metadata and safe error envelope. Control-plane timeout 5 s proposed; processor deadline is separate. Stale execution IDs cannot publish. Detailed field schemas are intentionally in OpenAPI and later implementation contract tests, not duplicated here.

## Durable PostgreSQL job lifecycle

Claim in short transaction: select eligible queued/retry jobs ordered by priority/availability with `FOR UPDATE SKIP LOCKED LIMIT n`; update state=RUNNING, attempt+1, worker, lease expiry, heartbeat; insert execution; commit. This allows concurrent workers without blocking on already claimed rows. Tune partial index, batch size and lease only after load/crash testing.

```mermaid
sequenceDiagram
 Client->>API: submit + idempotency key
 API->>DB: job/outbox transaction
 API-->>Client: 202 + status URL
 Worker->>DB: SKIP LOCKED claim + lease
 Worker->>Python: execution envelope
 Python-->>Worker: accepted; later result/failure
 Worker->>DB: progress/heartbeat and result transaction
 Client->>API: poll status/result
```

Transient errors schedule capped exponential backoff with jitter, initial maximum attempts 3 (proposed); permanent validation failures are terminal. Lease sweeper reclaims expired RUNNING jobs; exhausted jobs fail with `LEASE_EXPIRED`. Lease epoch/attempt and execution ID gate heartbeat/result commits; duplicate delivery is expected and idempotent. Cancellation persists request and is cooperative between bounded processor stages; cancellation and publication are serialized so cancelled work cannot publish. On restart, workers stop claiming, renew or release owned leases, then expired leases are recovered. Deadline supervisor terminates timed-out child process; temporary outputs are reconciled after lease expiry. Start CPU worker concurrency at one task per process and bounded memory; scale only after measured resource tests. No queue performance/recovery experiment has yet verified this proposal.

## Storage and security

Port: `put(temp stream, metadata)->ArtifactRef`, `get(ref)->stream`, `head`, `delete`; local filesystem adapter initially, object store later by port only. Server generates `<scope>/<domain>/<yyyy>/<uuid>/<safe-name>`; canonicalize and prove resolved path remains under root; never accept client path. Stream size/hash, validate MIME signature/extension and decompression dimensions, quota before publish. Write same-volume temp, checksum, flush, atomic rename, then DB metadata commit; crash can leave orphan file, swept by reconciliation. Deduplicate checksum only inside same scope/retention policy. Never overwrite immutable refs.

Authentication provider is unresolved; proposed OIDC JWT issuer/audience/signature validation, role set viewer/analyst/reviewer/admin and AOI scope policies. Worker identity uses short-lived audience-bound service credential or mTLS; no user/provider secret in job payload. Secrets injected from environment/secret mount, not source or logs. Validate uploaded geometry, raster dimensions, archives and media; apply request quotas, rate limits, time/memory bounds. Audit auth-sensitive reads/downloads and decisions, redact tokens/PII. Threat model/privacy review and provider credential rotation are release gates. No authentication scheme is finalized pending identity owner decision.

## Nonfunctional targets and tests

Proposed initial demo targets, not benchmarks: API read p95 ≤500 ms, enqueue p95 ≤1 s (excluding cold startup), job claim ≤2 s, stale lease recovery ≤60 s, checksum verification on 100% published artifacts, no loss of committed job state on app restart. Single-node demo availability only; no HA claim.

Tests: unit validation/algorithm; architecture dependency/no-cycle tests; Testcontainers PostgreSQL/PostGIS and Flyway schema checks; spatial SRID/validity/index queries; OpenAPI request/response compatibility; Python deterministic fixture/regression tests; concurrent SKIP LOCKED claims; retry/cancel/crash/lease recovery; end-to-end Compose vertical slice; auth scope/IDOR/upload path traversal/zip bomb/rate exhaustion security tests. CI blocks on compile/typecheck/lint/unit/contract/migration/security checks; performance targets become gates only after baseline is measured. Map each CL-<DOMAIN>-FR group to owner acceptance scenarios and common NFR to security, integrity, resource and recovery suites. Existing Water/Flood/Heat/vision experiments are regression evidence only, not domain acceptance.

## Runtime compatibility matrix (documentation check, not build verification)

| Component | Requested runtime/design | Compatibility status and action |
|---|---|---|
| Java / Spring Boot | Java 21; select Spring Boot 3.x compatible release | Spring Boot official current system requirements state Java 17+; Java 21 fits. Pin supported 3.x line and Gradle wrapper in build spike; not compiled here. |
| Gradle | Wrapper pinned with Spring Boot plugin | Java 21 supported by recent Gradle; exact wrapper/plugin combo must be checked and build-tested. |
| Python/FastAPI | Python 3.12 | Current FastAPI metadata supports Python 3.12; lock FastAPI/Pydantic/Uvicorn together and test scientific binary wheels in ARM64 container. |
| PostgreSQL/PostGIS | PostgreSQL with compatible PostGIS image | Official PostGIS image supports PostgreSQL major versions; select pinned matching tag, verify extensions and ARM64 manifest. |
| Flyway | Java migration runner aligned to PostgreSQL driver | Compatibility depends on selected Flyway/PG versions; verify migration smoke test before pin. |
| Node/React/TS | Node 24 LTS; React+TypeScript | Pin Node image and package lock; verify selected Vite/toolchain engine constraints. |
| MapLibre GL JS | TypeScript/WebGL browser library | TypeScript supported; verify browser/WebGL fallback and exact package version in frontend spike. |
| Scientific libraries | Python 3.12; Rasterio/GDAL, NumPy, PyProj, Shapely, Torch CPU as needed | Native ARM64 wheel/base-library compatibility unverified; build/test in target container, pin GDAL ABI. No GPU. |
| Containers/Compose | ARM64-compatible images | Inspect multi-arch manifests, pin digests and run clean Compose health/integration test; not performed here. |

References checked: [Spring Boot system requirements](https://docs.spring.io/spring-boot/system-requirements.html), [FastAPI Python metadata](https://github.com/fastapi/fastapi/blob/master/pyproject.toml), [PostGIS Docker image compatibility](https://github.com/postgis/docker-postgis), [MapLibre GL JS documentation](https://maplibre.org/maplibre-gl-js/docs/). Mutable “current” upstream docs are not version pins. Exact dependency compatibility remains implementation-time verification.
