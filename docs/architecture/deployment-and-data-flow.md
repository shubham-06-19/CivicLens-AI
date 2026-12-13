# Deployment and data flow

The local integration uses Java 25/Maven, Python 3.12.9, Node 24, PostgreSQL 17/PostGIS 3.5 and Docker Compose. This supersedes the original Java 21/Gradle proposal for the integrated foundation. The local PostGIS container is explicitly `linux/amd64` under ARM64 emulation. Other supported services use native compatible images. This is a single-node diagnostic foundation, not a production availability design.

```mermaid
flowchart TB
 B[Browser: React + TypeScript + MapLibre] -->|localhost:5173 same-origin API proxy| FE[Nginx frontend]
 FE -->|/api/v1| API[Spring Boot API :8080 private]
 B -->|authorization code + PKCE| KC[Keycloak :8180]
 API -->|OIDC/JWKS + service token| KC
 API --> PG[(PostgreSQL 17 + PostGIS 3.5 :5432 private)]
 API -->|durable claim + result transaction| PG
 API -->|short-lived service token / JSON| PY[FastAPI processor :8000 private]
 PY -->|asynchronous execution result| API
 API --> FS[(Shared local artifact volume)]
 PY --> FS
 CI[GitHub Actions] --> VER[Backend, processor, frontend checks]
```

Compose contains backend, processor, PostGIS, local Keycloak, a one-shot Keycloak bootstrap, and frontend Nginx. Flyway V001–V003 runs from backend startup. Database and processor ports are not published; the API is available through the frontend `/api/v1` same-origin proxy. Keycloak binds to loopback. Database and artifact volumes persist. CI runs Java/Maven, Python and frontend verification. No GPU, hosted inference API or paid service is required.

## Data and trust flow

The browser submits an authorized AOI or diagnostic command. Spring persists the command, job and audit record; claims the job with a fenced lease; obtains a short-lived audience-bound processor service token; and dispatches the versioned JSON envelope. Python runs the registered operation asynchronously and writes output to the shared volume. Spring polls by execution ID, validates result identity and artifact metadata, verifies the stored size and SHA-256, then transactionally persists artifacts, evidence, findings and terminal job state. The browser reads authorized status and results through the same-origin proxy.

The backend validates user JWT issuer, API audience, signature, expiry and flat role claims. The production principal claim defaults to standard OIDC `sub`; the local realm maps its fixed development account username to `civiclens_subject` because this local Keycloak access-token configuration omits `sub`. This local-only mapping is not a production identity pattern. The processor introspects service tokens against Keycloak and validates active status, issuer, processor audience and client identity. Keycloak's browser client uses authorization-code flow with PKCE. The separate direct-grant test client is imported only into the local realm for automated diagnostics; it is not a production authentication pattern. Provider credentials are not passed to these containers or job payloads.

Both backend and processor mount `/var/lib/civiclens/artifacts`. Artifact keys remain root-relative and metadata/authorization belongs to Spring. The diagnostic workflow checks checksum and owner access. The processor's execution registry is in memory; backend durable job state and lease recovery do not make a lost in-flight Python result durable. Long-running processors need heartbeat/lease renewal, cancellation propagation and restart reconciliation before production use.

## Ports and persistence

| Service | Container port | Host access | Health/readiness |
|---|---:|---|---|
| Frontend Nginx | 5173 | `127.0.0.1:5173` | HTTP `/` |
| Keycloak | 8080 | `127.0.0.1:8180` | management readiness port 9000 |
| Spring backend | 8080 | private network only; browser uses Nginx | Actuator readiness |
| FastAPI processor | 8000 | private network only | `/health/ready` |
| PostgreSQL/PostGIS | 5432 | private network only | `pg_isready` |

PostGIS uses `linux/amd64` emulation on ARM64. A named volume stores PostgreSQL data; another named volume stores artifacts. `docker compose down` retains both. `docker compose down -v` deletes both and is destructive to local data.

## Local setup

```sh
scripts/setup/bootstrap-local.sh
docker compose config
docker compose up --build -d
docker compose ps
docker compose --profile test run --build --rm backend-integration-tests
python3 scripts/testing/e2e-diagnostic.py
docker compose down
```

The bootstrap appends generated database, Keycloak, service-client and test-user secrets to `.env` only when each key is missing. It does not replace existing Bhoonidhi or Mapillary entries, does not print values and sets file mode 600. `.env` is ignored by Git. Browser login uses the imported local realm. The test harness obtains generated local analyst/viewer credentials in memory and does not log tokens or passwords. See root README for the short command sequence.

## Verification scope and limits

The end-to-end path runs only the smoke/diagnostic processor and reports its output as diagnostic metadata, not scientific analysis. The local stack does not validate domain algorithms, TLS termination, production identity lifecycle, backup/restore, retention/deletion, multi-replica volume behavior, quotas, high availability or long-running lease renewal. These remain release gates. The Compose integration tests authentication, AOI rejection, idempotency, processor failure finalization, result/evidence/artifact persistence, checksum integrity and cross-user artifact denial.
