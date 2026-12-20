# Evidence index

This index links evidence for project tasks. Add records only after the work has been performed; report limitations and unavailable checks plainly.

| Task ID | Date | Evidence | Summary | Limitations |
| --- | --- | --- | --- | --- |
| CL-D01-001 | 2026-12-10 | [Initial execution record](CL-D01-001.md) | Project initialization and initial environment inspection | Initial RAM/Git identity limitations were later remediated; see closure record |
| CL-D01-001-FIX | 2026-12-10 | [Remediation and initialization record](CL-D01-001-FIX.md) | Environment remediation, runtime proposal, and creation of 104 nested directories | Docker daemon socket inaccessible; Git email remains the supplied placeholder; license pending owner approval |
| CL-D01-002 | 2026-12-12 | [Requirements engineering record](CL-D01-002.md) | Product baseline, 70 functional and 15 non-functional requirements, traceability and delivery planning | All requirements proposed; official rules, data-provider feasibility, and technical stack remain unverified |
| CL-D01-003A-DEBUG | 2026-12-12 | [Python environment validation record](CL-D01-003A.md) | Diagnosed GeoTIFF cleanup assertion; smoke suite 6/6 and regression tests 2/2 passed | Python 3.9.6; Docker daemon inaccessible; HTTPS warning due to LibreSSL |
| CL-D01-003B | 2026-12-12 | [Satellite catalogue integration record](CL-D01-003B.md) | Real Earth Search returned five Sentinel-2 L2A scenes with green, NIR and SCL assets | Catalogue discovery only; no raster acquisition/analysis; licensing review still needed |
| CL-D01-003C | 2026-12-12 | [Real raster acquisition record](CL-D01-003C.md) | Retrieved and aligned real Green, NIR and SCL AOI raster windows; 11 satellite tests passed | No NDWI or area calculation yet; generated raster files remain local/ignored |
| CL-D01-003D | 2026-12-12 | [Water analysis record](CL-D01-003D.md) | Exploratory NDWI and surface area from acquired raster; suite 16/16 passed | Threshold unvalidated; AOI includes non-lake land |
| CL-D01-003E | 2026-12-12 | [Historical comparison record](CL-D01-003E.md) | Two real observations compared on common valid pixels; conservation identity and 21 tests passed | Exploratory NDWI, no validated lake boundary, no causal interpretation |
| CL-D01-003F-02-ISRO | 2026-12-12 | [EOS-04 acquisition record](CL-D01-003F-02-ISRO.md) | Retrieved selected EOS-04 Level-2B HH/HV, quality-mask, and incidence-angle members; calibrated and aligned two real observations | Relative orbit unavailable; common-valid incidence-angle means differ by 10.7313°; flood segmentation not implemented |
| CL-D01-003F-02-GEOMETRY | 2026-12-12 | [EOS-04 geometry resolution record](CL-D01-003F-02-GEOMETRY.md) | Selected and acquired a May 22 repeat-cycle baseline; 99.9733% common valid coverage and 99.9390% of pixels within 2° LIA difference | Relative-orbit field and explicit beam/sub-swath identifiers unavailable; orbit repeat is supported by absolute orbit increments and 17-day cycle, not a provider relative-orbit field |
| CL-D01-003F-03 | 2026-12-12 | [EOS-04 exploratory flood analysis record](CL-D01-003F-03.md) | Ran Otsu-derived HH/HV candidate masks, validity-aware speckle filtering, incidence/change sensitivity, and area accounting on the replacement baseline/event pair | Exploratory low-backscatter candidates only; no independent flood reference or accuracy validation; relative orbit and beam/sub-swath fields unavailable |
| CL-D01-003F-04A | 2026-12-12 | [Flood algorithm and acquisition validation record](CL-D01-003F-04A.md) | Flood regression suite 42/42 passed; saved output counts, areas, conservation and GeoJSON validated | Exploratory candidate classes only; no independent flood reference or accuracy validation; no acquisition repeated |
| CL-D01-003F-04B | 2026-12-12 | [Independent flood reference assessment](CL-D01-003F-04B.md) | Retrieved and aligned a real Copernicus GFM extent layer; compared it with resolved EOS-04 classes over 78.6732% common AOI coverage | Product-to-product metrics are exploratory: GFM date is six calendar days later, algorithms differ, catalogue license field conflicts with CEMS terms; no ground truth or NRSC GIS layer |
| CL-D01-003F | 2026-12-12 | [Consolidated EOS-04 Flood PoC evidence](CL-D01-003F.md) | Consolidates acquisition, geometry, exploratory analysis, regression and reference-assessment records | Flood remains EXPLORATORY_ONLY; independent accuracy validation NOT_EXECUTED |
| CL-D01-003F-05 | 2026-12-12 | [Flood PoC closure record](CL-D01-003F-05.md) | Full satellite suite 42 passed, 0 failed; README, algorithm, manifest, traceability and risks updated | No independent accuracy validation; no production or Heat work |
| CL-D01-003G-01 | 2026-12-12 | [Landsat surface-temperature acquisition record](CL-D01-003G-01.md) | Acquired real Landsat 8 ST_B10, QA_PIXEL and ST_QA AOI windows; 30 m grid, 100% QA-valid coverage | Earth Search assets were requester-pays; one Planetary Computer fallback used; one date only, no hotspots or NDVI analysis |
| CL-D01-003G | 2026-12-12 | [Consolidated Heat PoC completion record](CL-D01-003G.md) | Retrieved only Sentinel-2 red/NIR/SCL AOI windows, calculated Celsius, NDVI and exploratory hotspot overlap; full suite 50/50 passed | LST is not air temperature or individual exposure; three-day optical/thermal difference; relative hotspots unvalidated |
| CL-D01-004A | 2026-12-12 | [CPU visual AI feasibility record](CL-D01-004A.md) | Selected DINOv2-S/14, conditional MobileNetV3-Small fallback and pHash duplicate triage | Selection does not establish domain accuracy; see CL-D01-004 closure |
| CL-D01-004B | 2026-12-12 | [Road imagery acquisition feasibility record](CL-D01-004B.md) | KartaView sample had no records; authenticated Mapillary retry acquired and validated 20 attributed Powai thumbnails | CC BY-SA 4.0 attribution/ShareAlike applies; coverage is a small sample and capture dates span 2015–2022 |
| CL-D01-004C | 2026-12-12 | [CPU visual AI inference benchmark](CL-D01-004C.md) | Pinned DINOv2-S/14 generated 20 normalized CPU embeddings; offline reload passed; exact and pHash duplicate checks ran | General similarity only; no CivicLens class accuracy validation; pHash crop miss observed; one-host latency/RSS |
| CL-D01-004 | 2026-12-13 | [Consolidated visual AI feasibility closure](CL-D01-004.md) | CPU embedding/offline PoC and duplicate checks documented; 56 reported regression tests passed | DOMAIN_CLASSIFICATION_NOT_VALIDATED; PRODUCTION_DETECTORS_NOT_IMPLEMENTED; macOS LibreSSL warning; Mapillary CC BY-SA obligations apply |
| CL-D01-005A | 2026-12-13 | [System architecture design record](CL-D01-005A.md) | Proposed modular monolith, Python processing boundary, durable jobs, deployment/data flows, ADRs and parallel ownership | Compatibility assumptions and detailed contracts remain for CL-D01-005B; no production implementation |
| CL-D01-005B | 2026-12-13 | [Detailed architecture and readiness record](CL-D01-005B.md) | Proposed DB/API/job/security/runtime/testing contracts and implementation checklist | No code, migration, build or runtime compatibility test; auth and retention decisions remain open |
| CL-D01-005C | 2026-12-13 | [Architecture and contract freeze record](CL-D01-005C.md) | Resolved track-blocking contract choices and assigned exclusive A/B/C/integration ownership | Runtime patch and deployment-specific settings require implementation-time validation; no code/tests performed |
| CL-D01-006D | 2026-12-13 | [Integrated core foundation record](CL-D01-006D.md) | Compose stack and local OIDC ran; PostGIS migrations and tests passed; authenticated diagnostic job, artifact, evidence and finding retrieval passed | Diagnostic-only execution; domain modules remain unimplemented; provider credentials are empty in local `.env` and must be restored before provider use |
| CL-D02-008 | 2026-12-15 | [Flood Intelligence vertical-slice record](CL-D02-008.md) | Flood API, selection persistence, processor adapter, isolated dashboard and Compose overlay added; reused real EOS-04 rasters and reproduced 6,522 candidate pixels / 2,113,128 m²; satellite 50, Flood processor 12, frontend 7 tests passed | EXPLORATORY_ONLY; no live Bhoonidhi access or integrated Compose workflow because credentials and Docker socket are unavailable; six PostGIS tests skipped; shared result/route registration remains for integration |
| CL-D02-009 | 2026-12-15 | [Heat Intelligence vertical-slice record](CL-D02-009.md) | Heat-owned API, processor, result mapper and dashboard component added; cached real March 2025 analysis results recorded; Heat processor 8, backend 17 with 6 skipped, frontend 7 reported passed | EXPLORATORY_ONLY; shared route/dispatcher integration and Compose workflow were pending; polygon clipping uses a different denominator than the earlier rectangular-window PoC |
| CL-D02-010 | 2026-12-15 | [Atmospheric Intelligence vertical-slice record](CL-D02-010.md) | Acquired two real S5P-PAL AER_OT granules; generated regional AOT artifacts and passed 11 processor unit tests, backend and frontend checks | Exploratory AOT only; 3 common comparison cells, source redistribution rights unresolved, no AQI/surface PM or independent accuracy validation, and shared app registrations/Docker integration pending |
| CL-D02-011 | 2026-12-15 | [Four-domain integration record](CL-D02-011.md) | Registered Water, Flood, Heat and Atmosphere processors, API result adapters and frontend routes; corrected real Water NDWI validity and comparison | Docker daemon socket absent; Compose services, migrations and authenticated domain workflows not executed; Water common coverage 16.0901%; Atmosphere source data/rights unavailable |
| CL-D02-011-R2 | 2026-12-15 | [OIDC and runtime acceptance](CL-D02-011-R2.md) | Fixed exact callback registration and verified four authenticated domain jobs, persisted findings and artifact integrity | Exploratory workflows; source and scientific limitations remain; Flood and Heat use cached real data |
| CL-D03-012 | 2026-12-15 | [Nutrition Intelligence record](CL-D03-012.md) | Authorized image submission, assisted menu review, duplicate and similarity workflows | Food classification remains unvalidated and requires human review |
| CL-D03-014 | 2026-12-15 | [Cross-domain intelligence acceptance](CL-D03-014.md) | Scoped retrieval, grounded answers, reports and isolated Batch 1 acceptance | Real local LLM inference and shared frontend route registration remain pending |
| CL-D03-015 | 2026-12-16 | [Batch 2 integration and runtime acceptance](CL-D03-015.md) | Authenticated Nutrition, Roads and grounded Intelligence workflows passed, with prior domain results preserved | Cached imagery, exploratory human review and deterministic answers; live Mapillary and local LLM inference unavailable |
| CL-D03-018 | 2026-12-16 | [Development intelligence](CL-D03-018.md) | AOI-scoped projects, exploratory spectral comparison, artifacts and review | Low common coverage and unverified orbit; shared registration pending |
| CL-D03-019 | 2026-12-16 | [Final all-domain integration](CL-D03-019.md) | Authenticated runtime acceptance across ten domains and regression verification | Human-assisted visual review, exploratory scientific findings and deterministic intelligence |

## Model usage

See [`model-usage.csv`](model-usage.csv). Only genuine model use is recorded; deterministic geospatial processing has no model-usage row.

### CL-D04-023

[Unified intelligence enhancement integration](CL-D04-023.md) records the
authenticated workflows, private Qwen inference, visual abstentions,
scientific diagnostics, tests and remaining limitations.

### CL-D04-024

[Unified nontechnical UX design](CL-D04-024.md) records the source-based audit,
design system, wireframes, ownership plan and proposed browser acceptance checks.

### CL-D04-026

[Unified UX runtime acceptance](CL-D04-026.md) records authenticated responsive
routes, saved results, cached jobs and report checks. A full accessibility audit
remains pending.

### CL-D05-027

[Release audit](CL-D05-027.md) records checks, fixes and outstanding risks.

- [CL-D05-027B release remediation](CL-D05-027B.md) — provider controls, dependency dispositions and authenticated regression checks.

- [CL-D05-027C bounded release closure](CL-D05-027C.md) — verified local profile and deployment limits.

- [CL-D05-028 local feature freeze](CL-D05-028.md) — ten-domain acceptance, reliability, timing and clean installation handoff.

- [CL-D06-029A release preparation](CL-D06-029A.md) — release preparation; CL-D06-029A-01-R1 real-photo loader and repeat-run demonstration verified; evaluator packaging and source-archive verification recorded; independent install remains CL-D06-029B.

- [CL-D06-029B](CL-D06-029B.md) — independent source extraction, fresh installation and demo acceptance.

- [CL-D06-030A](CL-D06-030A.md) — consolidated Codex evidence pack and validation.

- [CL-D06-030B](CL-D06-030B.md) — independent evidence quality review and standalone reading copy.

- [CL-D06-031A](CL-D06-031A.md) — government-focused presentation and visual verification.

- [CL-D06-031A-R1](CL-D06-031A-R1.md) — authenticated presentation captures, provenance and visual review.

- [CL-D06-031B](CL-D06-031B.md) — government demonstration video and validation.

- [CL-D06-031B-R2](CL-D06-031B-R2.md) — Sarvam narration synchronization and validation.

- [CL-D06-032A](CL-D06-032A.md) — judge-facing submission content and publication checklist.

- [CL-D06-029C](CL-D06-029C.md) — local image-only Docker release acceptance and publication boundary.

- [CL-D06-033A](CL-D06-033A.md) — publication clearance review and outstanding owner actions.

- [CL-D06-033A-R1](CL-D06-033A-R1.md) — sanitized publication candidate and validation.

- [CL-D06-033B](CL-D06-033B.md) — public Docker Hub images and signed-out registry installation acceptance.

- [CL-D06-033C](CL-D06-033C.md) — public evaluator release preparation and publication verification.

- [CL-D06-035](CL-D06-035.md) - final evidence and owner-cleared media release.
