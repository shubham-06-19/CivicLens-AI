# CL-D02-011 integration amendment

This amendment records implementation-level integration for Water, Flood, Heat and Atmosphere. It does not replace the frozen modular boundaries or make domain acceptance claims.

## Runtime and domain registrations

- Backend runtime remains the authorized Java 25 / Maven amendment; Python processor image remains Python 3.12.9; frontend image remains Node 24.
- `processor/app/main.py` registers `water/analysis`, `flood/analysis`, `heat/analysis`, and `atmosphere/analysis` alongside the separately scoped diagnostic operation. NetCDF4 is pinned in the processor dependencies for the S5P AER_OT reader.
- Spring accepts Atmosphere in the domain enum. Four domain result adapters translate each module's result into the frozen generic artifact, finding and evidence persistence contract. Domain modules own their finding types, provenance, limitations and status. The shared execution coordinator loads AOI geometry and bbox from the authorized database AOI and overwrites any caller-supplied geometry before dispatch.
- The frontend routes Water, Flood, Heat and Atmosphere through the shared authenticated shell. Heat uses the locally cached March 9/12 pair in the root Compose development setup; local experiment inputs are mounted read-only. Flood experiment code and cached raster inputs are similarly mounted read-only. Artifact storage remains the existing shared volume.

## Persistence and migration allocation

Existing migrations V001–V003 remain core-owned; V100–V109 Water, V110–V119 Flood and V120–V129 Heat remain unique. Atmosphere requires no new domain table for the current regional finding because generic jobs/findings/evidence/artifacts hold its result; V190–V199 remain its reserved band if future domain-specific persistence is needed. No schema migration was added in this integration.

Result publication remains fenced by the existing execution id, worker, lease epoch and attempt checks. The core transaction persists artifacts, findings and provenance evidence, then invokes Water and Heat domain persistence hooks before finalizing the job in the same transaction. These hooks link domain query records to the already persisted generic findings and do not emit duplicate or diagnostic findings. Flood findings preserve `EXPLORATORY_ONLY` and independent validation `NOT_EXECUTED`.

## Scientific handling

- Water applies product scale/offset once. Negative corrected reflectances and numerically ill-conditioned denominators are unknown, not clipped or segmented. Corrected comparison coverage is 16.0901%; area remains exploratory and not lake-specific.
- Flood candidate transitions remain exploratory; no confirmed inundation or accuracy claim is made.
- Heat keeps the strict AOI polygon-cell mask, P90 land hotspot and P25 NDVI overlay. Counts from the earlier rectangular acquisition window use a different denominator; the three-day optical/thermal offset remains explicit. Surface temperature is not air temperature or individual exposure.
- Atmosphere is dimensionless 494 nm AOT from a nominal 5 km aggregation of kilometre-scale footprints. The 3-cell pair is not presented as a trend, AOT is not surface PM/AQI, and source redistribution rights remain unresolved.

## Execution status

Static contract registration, backend Maven verification, frontend tests/build, Compose configuration parsing, and cached Water comparison were checked in CL-D02-011. The Docker daemon socket was missing in that execution environment, so Compose containers, database migrations, OIDC and authenticated cross-service domain workflows were not run. Module readiness remains conditional on those end-to-end checks.

### Runtime verification

The subsequent [CL-D02-011-R2 record](../../evidence/CL-D02-011-R2.md) records successful authenticated jobs for all four domains, including artifact integrity and persisted findings/evidence. Browser sign-in and safe return were checked on both local origins. These are integration checks of exploratory workflows, not scientific validation or production acceptance.
