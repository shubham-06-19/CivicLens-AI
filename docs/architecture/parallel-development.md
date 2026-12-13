# Parallel implementation and ownership

This is a proposed CL-D01-005A workflow. Start parallel domain work only after CL-D01-005B freezes contracts and core foundation APIs.

## Work allocation

| Workstream | Backend ownership | Processor ownership | Frontend ownership |
|---|---|---|---|
| Water | `backend/domains/water` | `processor/app/domains/water` | `frontend/src/features/water` |
| Flood | `backend/domains/flood` | `processor/app/domains/flood` | `frontend/src/features/flood` |
| Heat | `backend/domains/heat` | `processor/app/domains/heat` | `frontend/src/features/heat` |
| Nutrition | `backend/domains/nutrition` | `processor/app/domains/nutrition` | `frontend/src/features/nutrition` |
| Roads | `backend/domains/roads` | `processor/app/domains/roads` | `frontend/src/features/roads` |
| Intelligence | `backend/domains/intelligence` | `processor/app/domains/intelligence` | `frontend/src/features/intelligence` |
| Sanitation | `backend/domains/sanitation` | `processor/app/domains/sanitation` | `frontend/src/features/sanitation` |
| Education | `backend/domains/education` | `processor/app/domains/education` | `frontend/src/features/education` |
| Development | `backend/domains/development` | `processor/app/domains/development` | `frontend/src/features/development` |

Each session owns its route, tests and domain migration files. `frontend/src/layouts`, `components`, `maps`, `services`, `types`, `hooks`, `backend/common`, `backend/application`, processor core, Compose, CI and shared migrations have a named foundation owner; domain sessions propose changes through review and do not edit them concurrently.

## Shared contracts and integration

Foundation owner publishes versioned command/result DTOs, job states, `ArtifactRef`, error codes, auth policy hooks and migration conventions with contract tests. Domain owners may depend only on these public contracts, not another domain package/schema. Public cross-domain consumption uses explicit query ports/events with authorization and provenance. Contract changes require foundation-owner approval and coordinated version updates.

Use one branch/worktree per session (`codex/<task>-<domain>`). Keep commits focused; no shared mutable worktree. Domain migrations use `V<release>_<domain>_<sequence>__<description>.sql`, with a centrally allocated release/sequence registry to prevent Flyway collisions; only the migration owner assigns numbers. Domain SQL touches only domain-owned tables and uses shared tenant/audit keys by contract.

Each workstream supplies unit tests, API/processor contract tests and migration checks. Integrate by merging foundation contracts first, then domain branches one at a time into an integration branch; run full CI after each merge. Resolve conflicts with the owning stream. No direct pushes to release branch; release owner checks dependency direction, schema collisions, auth isolation, provenance, license and status claims.
