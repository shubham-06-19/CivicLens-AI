# Cross-domain intelligence

The Spring module reads the public core finding and evidence records for up to four explicitly authorized areas. It accepts bounded natural-language questions, ISO dates and optional domain filters. Supported domains register a `DomainEvidenceAdapter` with their public finding field paths, observation dates, terms and limitations. Register another adapter as a Spring component to add a domain. Keep its metrics on an explicit allowlist and never execute source text.

## API

- `GET /api/v1/intelligence/areas` lists accessible areas.
- `POST /api/v1/intelligence/queries` accepts `question`, `areaId`, optional `additionalAreaIds` (up to three), `domains`, `from` and `to`. Named areas can be resolved with `in "Area name"` when no ID is supplied. Ambiguous names require an explicit scope.
- `GET /api/v1/intelligence/queries?areaId=...` lists the caller's history for the primary area.
- `GET /api/v1/intelligence/queries/{id}` and `.../{id}/report` return the caller's saved answer or a plain-text attachment. All areas are reauthorized on retrieval.

The latest successful, nonsuperseded exploratory or validated finding per domain and area is selected from a bounded recent set. Citations reference the core finding, job, evidence, observation and available artifact identifiers. The public core APIs enforce access when opening those links. A stored Water comparison with a valid common mask and conservation identity can answer historical change questions. Other temporal comparisons abstain until comparable paired observations are supported. Date filters use the metric's observation date. No cross-domain causal or health inference is made.

## Local inference

Deterministic answers are the default. Optional Ollama inference orders approved sentences only. A response must be an exact permutation of approved claim IDs, so model output cannot introduce facts or citations. The adapter requires a pinned digest matching the local model inventory, forces CPU inference, limits time and falls back on any failure.

Set `CIVICLENS_OLLAMA_ENABLED=true`, `CIVICLENS_OLLAMA_URL` to an allowed local address or the private `ollama` service, `CIVICLENS_OLLAMA_MODEL` and `CIVICLENS_OLLAMA_DIGEST` to the full locally verified digest. The default candidate `qwen2.5:7b` is listed as 4.7 GB Q4_K_M under Apache-2.0 in the [official Ollama library](https://ollama.com/library/qwen2.5:7b). Runtime memory also depends on context and concurrent requests. Review the local model license and digest before enabling. No model is downloaded by the application.

## Shared integration

Register `IntelligenceDashboard` from `frontend/src/features/intelligence/IntelligenceDashboard.tsx` at `/intelligence` in the shared frontend router and remove that path from the placeholder list. The existing sidebar already links to it. The backend component scan and Flyway discover the module and V150 automatically. Deploy the rebuilt backend and frontend through the integration owner. No Compose change is needed for deterministic mode. A private Ollama service and its environment variables are optional integration work.

The module reads core public result records and avoids domain-private tables. The query history contains user questions and evidence snapshots, so apply the deployment's retention and backup policy. Reports and history are restricted to the requesting principal and recheck area authorization.
