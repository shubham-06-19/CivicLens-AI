# CivicLens AI — System HLD (CL-D01-005A)

**Status:** proposed architecture; no production components are implemented by this document. The validated satellite and visual experiments remain PoCs. Java 21/Spring/Gradle, Python 3.12/FastAPI, React/TypeScript, MapLibre, PostgreSQL/PostGIS, Flyway and Compose are compatibility assumptions for containerized development. No dependencies were installed or runtime compatibility tested in this task; confirm exact versions in the CL-D01-005B build spike.

## System shape

Use a modular monolith for civic business workflows and durable job state. A separately deployable Python worker performs bounded scientific/visual computation. The browser submits commands and polls job resources; it never waits for analysis in a long synchronous request.

```mermaid
flowchart LR
  U[React + TypeScript] -->|HTTPS JSON API| S[Spring Boot modular monolith]
  U --> M[MapLibre GL]
  S --> DB[(PostgreSQL + PostGIS)]
  S --> F[Local filesystem storage adapter]
  S -->|durable job + outbox/claim| DB
  W[Python 3.12 FastAPI worker] -->|claim/heartbeat/result| S
  W --> DB
  W --> F
  S --> D[Water / Flood / Heat / Nutrition / Roads / Intelligence / Sanitation / Education / Development]
  D -->|public domain contracts only| D
```

## Ownership and boundaries

Spring packages: `backend/domains/{water,flood,heat,nutrition,roads,intelligence,sanitation,education,development}` own validation, rules, domain records and persistence mappings. They may depend on shared `backend/common` public primitives and generic application ports; they may not import another domain's internals. Cross-domain reads use versioned public query/result contracts, never table joins or internal service calls. Shared infrastructure contains generic auth, job, storage, provider-client, provenance, audit, reporting, error and telemetry mechanisms only.

Python packages: `processor/app/domains/<domain>` own processor entry points and scientific rules; `processor/app/core` owns generic execution envelope, artifact IO, health and error mapping. Spring owns business authorization, job lifecycle and publication; Python owns deterministic computation. Neither service writes another domain's records directly.

Each finding carries a source observation/time, source and license/attribution, AOI and valid coverage, algorithm/model identifier and version, parameters, uncertainty, status (`exploratory`, `validated`, or `rejected`), limitations and evidence references. Preserve source dates and distinguish unknown from negative. Findings are immutable revisions; corrections create a new revision. Intelligence can cite only authorized findings/evidence, must abstain for missing or contradictory support, and may not invent metrics. DINOv2 embeddings are not domain classifiers. Flood and Heat remain exploratory pending independent validation.

## Core ports and responsibilities

| Boundary | Contract/responsibility | Requirement mapping |
|---|---|---|
| AuthN/AuthZ | `Principal`, role/policy check, AOI-scoped authorization before reads, writes and artifact access | COMMON FR-001–017; COMMON NFR-001–003 |
| AOI/geospatial | versioned AOI geometry, CRS, provenance, validation and PostGIS query port | COMMON FR geospatial; WATER/FLOOD/HEAT FR-001 |
| Acquisition | provider adapter returns source metadata, license, dates, asset refs and bounded retrieval result | WATER/FLOOD/HEAT FR-001; COMMON NFR-004 |
| Artifact store | `put/get/head/delete` with opaque `ArtifactRef`, checksum, media type and retention metadata; local FS first | COMMON NFR-004–005 |
| Jobs | durable `Job`, state transitions, idempotency key, attempt, lease, cancel flag, deadline and progress | COMMON FR-async/job; COMMON NFR-006–008 |
| Provenance/findings | append-only evidence references and versioned analytical result, coverage, uncertainty and validation state | COMMON NFR-004–005; domain FRs |
| Model execution | model ID/revision/license, runtime/device, preprocessing, parameters, artifact and outcome | INTELLIGENCE FR-001–007; COMMON NFR-009 |
| Audit/report | actor/action/resource audit; report builder consumes authorized immutable findings | COMMON FR-report/audit; COMMON NFR-009–011 |
| API errors/observability | stable problem codes/correlation ID; structured redacted logs, metrics, traces and health | COMMON NFR-009–011 |
| Frontend shell | route-level feature ownership, typed API client, auth session, job polling and accessible map layers | domain FR map/report; COMMON NFR-010 |

## Job and processing contract

1. API authorizes request, validates domain command and AOI, persists job plus outbox record and returns `202 Accepted` with job ID.
2. A DB-backed dispatcher/worker claims a leased job transactionally. Claim uses stable idempotency key `(tenant, domain, request-key)`; processor receives execution ID, job ID, domain/version, parameters, source observation refs and artifact refs. It never receives credentials embedded in the payload.
3. Python fetches authorized inputs via artifact/provider ports, validates checksums and schemas, writes outputs to temporary artifact keys, then publishes result metadata and checksums. Spring verifies execution ID/current lease, idempotently records output refs and transitions terminal state.
4. Retry only transient failures with capped exponential backoff and attempt limits. Permanent input/validation errors are terminal. Cancellation sets a durable request; worker checks between bounded stages and cannot publish after cancellation. Timeout/lease expiry allows recovery; duplicate delivery is expected and safe. Restart recovery reclaims expired leases; reconciliation marks orphan temporary artifacts for garbage collection.
5. Frontend polls `GET job` with backoff or uses later push transport; job endpoints expose progress/status and result links. Long-running work is never a synchronous browser request.

Failure envelope includes stable error code, safe message, retryability, execution ID and correlation ID; no secrets or raw sensitive payloads. Artifact refs are opaque, tenant/domain authorized and checksummed. Local filesystem adapter is replaceable without domain imports.

## Delivery sequence

1. CL-D01-005B: freeze API/job/artifact/evidence contracts, schema and migration ownership.
2. Core foundation: build/CI, auth, PostGIS/Flyway, artifact port, durable job lifecycle, audit/provenance and processor envelope.
3. Integrate one narrow validated Water workflow and contract tests.
4. Add independent domain modules behind contracts; retain Flood/Heat as exploratory and Intelligence as evidence-grounded abstaining retrieval.
5. Release hardening: auth isolation, recovery, privacy/license review, ARM64 Compose, backup and submission evidence.

Requirement references: common capabilities map to CL-COMMON-FR/NFR; domain boundaries map to CL-WATER, FLOOD, HEAT, NUTRITION, ROADS, INTELLIGENCE, SANITATION, EDUCATION and DEVELOPMENT FR groups in `docs/requirements/functional-requirements.md`. Mapping is design traceability, not acceptance completion.
