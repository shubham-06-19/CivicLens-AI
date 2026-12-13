# Deployment and data flow

Proposed local/hackathon deployment; no runtime compatibility was installed or verified in CL-D01-005A.

```mermaid
flowchart TB
 B[Browser: React + TypeScript + MapLibre] -->|HTTPS| API[Spring Boot API]
 API --> PG[(PostgreSQL + PostGIS)]
 API --> FS[(Local artifact volume)]
 API -->|persist job + outbox| PG
 W[Python 3.12 processing worker / FastAPI internal control] -->|claim, heartbeat, result| PG
 W --> FS
 CI[GitHub Actions] --> IMG[Build/test ARM64-compatible images]
 IMG --> DC[Docker Compose: API, worker, Postgres]
```

Compose services: API, processor worker, PostgreSQL/PostGIS and a persistent local artifact volume. Flyway runs as a controlled API/startup migration step with one migrator; workers never migrate schemas. GitHub Actions runs Java/Gradle checks, Python tests, frontend type/lint/build, contract checks and Compose smoke tests on supported architecture. Pin base image versions/digests after the CL-D01-005B compatibility spike. Do not require a GPU, hosted inference API, or paid service.

Data flow: browser submits authorized domain command → API stores command/job/audit → worker claims durable job → processor reads versioned input artifact references and computes → worker returns result metadata/output refs/checksums → API verifies execution and persists immutable finding/provenance → browser reads authorized status, map layers and report. Source dates, licenses/attribution, algorithm/model versions, valid coverage, uncertainty, evidence refs and exploratory/validated status travel with each result. Raw data and secrets are not placed in job messages or logs.

Local filesystem is the first storage adapter, not a domain API. Backups, path traversal protection, size quotas, retention/deletion and multi-replica shared-volume behavior require explicit deployment validation before production.
