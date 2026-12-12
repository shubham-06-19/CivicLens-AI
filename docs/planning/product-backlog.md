# Product backlog

Priorities reflect the discovery task. Estimates are not assigned because staffing, provider access, and feasibility are unresolved. All items are unstarted.

## P0 — evidence foundation and first vertical slice

1. Resolve environment blockers, confirm official rules and project license; create architecture decision records.
2. Prove one satellite catalog/search and download path for a small AOI, including terms, ARM64 operation, and storage constraints.
3. Build the Water vertical slice: AOI → real image → masks/index/area → provenance persistence → API → MapLibre display and date comparison.
4. Add test fixtures/reference areas, job progress/failure behavior, security controls, and reproducible setup for the slice.
5. Reuse acquisition, provenance, raster, map, and job foundations for Flood observed inundation and Heat LST/vegetation layers.
6. Build Nutrition evidence workflow using authorized non-identifying imagery, menu comparison, reuse flagging, and human review.
7. Add AI Intelligence only over stored findings/evidence with controlled retrieval, citations, and adversarial validation.

## P1 — secondary domains

8. Roads imagery source feasibility, coverage/quality assessment, detection, segment association, duplicate consolidation.
9. Sanitation image observations and review.
10. Education visible facility findings and review.
11. Development historical change and milestone comparison.

## Release hardening (protected capacity)

- Integration, regression, security/privacy, performance/resource tests.
- ARM64 clean deployment and documented reproducible release or live URL.
- Review, evidence pack, setup guide, source/asset licenses, and final acceptance status.
- Defer incomplete P1 domains transparently; do not describe placeholders as operational.
