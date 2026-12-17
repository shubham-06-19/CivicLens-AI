# Requirements traceability matrix

The formal product requirement status remains `Proposed` unless a task record explicitly marks limited PoC evidence. This does not mean that no foundation code exists: CL-D01-006D implements and integration-tests shared infrastructure through a diagnostic-only workflow. The matrix indexes all 70 functional requirements and 15 non-functional requirements to validation methods and planned artifacts; it does not promote domain requirements to production acceptance. Requirement details and acceptance conditions remain canonical in the linked catalogs.

| Requirement IDs | Domain | Priority | Validation / planned evidence | Requirement detail |
|---|---|---|---|---|
| CL-COMMON-FR-001–017 | Common | P0 | API, schema, job, map, report, audit, and provider integration tests; evidence provenance walkthrough | [Functional requirements](functional-requirements.md) |
| CL-ROADS-FR-001–007 | Roads | P1 | Licensed provider discovery, labeled image evaluation, duplicate review, map acceptance | [Functional requirements](functional-requirements.md); visual feasibility PoC does not validate road classification or production detectors |
| CL-FLOOD-FR-001–009 | Flood | P0 | Satellite event case study, permanent-water fixture, reference area, independent retrospective validation | [Functional requirements](functional-requirements.md) |
| CL-WATER-FR-001–006 | Water | P0 | Real small-AOI acquisition, index reference raster, cloud mask, labeled area comparison, map workflow | [Functional requirements](functional-requirements.md) |
| CL-HEAT-FR-001–006 | Heat | P0 | Product scale-factor check, reference raster, hotspot/NDVI overlay, historical comparison review | [Functional requirements](functional-requirements.md) |
| CL-NUTRITION-FR-001–008 | Nutrition | P0 | Licensed labeled meal evaluation, duplicate fixtures, privacy, discrepancy review workflow | [Functional requirements](functional-requirements.md); Indian food classification DOMAIN_CLASSIFICATION_NOT_VALIDATED |
| CL-SANITATION-FR-001–003 | Sanitation | P1 | Licensed/authorized image evaluation, provenance and human review | [Functional requirements](functional-requirements.md) |
| CL-EDUCATION-FR-001–003 | Education | P1 | Non-identifying facility fixtures, declaration comparison, role/review audit | [Functional requirements](functional-requirements.md) |
| CL-DEVELOPMENT-FR-001–004 | Development | P1 | Source feasibility, curated before/after review, milestone and map workflow | [Functional requirements](functional-requirements.md) |
| CL-INTELLIGENCE-FR-001–007 | Intelligence | P0 | Permission isolation, grounded-answer suite, unsupported-query adversarial tests, report citation audit | [Functional requirements](functional-requirements.md) |
| CL-COMMON-NFR-001–003 | Common | P0 | Auth/security tests, privacy threat review, upload lifecycle tests | [Non-functional requirements](non-functional-requirements.md) |
| CL-COMMON-NFR-004–005 | Common | P0 | Provenance audit and tamper/integrity test | [Non-functional requirements](non-functional-requirements.md) |
| CL-COMMON-NFR-006–008 | Common | P0 | ARM64 clean deployment, resource benchmark, job failure/retry tests | [Non-functional requirements](non-functional-requirements.md) |
| CL-COMMON-NFR-009–011 | Common | P0 | Architecture/dependency review, accessibility review, log and observability tests | [Non-functional requirements](non-functional-requirements.md) |
| CL-COMMON-NFR-012 | Common | P1 | Backup restore drill and migration checks | [Non-functional requirements](non-functional-requirements.md) |
| CL-COMMON-NFR-013–014 | Common | P0 | Provider/cost audit; adversarial grounding and citation test | [Non-functional requirements](non-functional-requirements.md) |
| CL-COMMON-NFR-015 | Common | P1 | Reproducible benchmark on declared hardware and data | [Non-functional requirements](non-functional-requirements.md) |

## Coverage summary

- Functional catalog: 70/70 requirements indexed by the matrix.
- Non-functional catalog: 15/15 requirements indexed by the matrix.
- Total: 85/85 requirements mapped to a validation approach. The baseline counts below are historical; the foundation integration update at the end records current exercised infrastructure scope. Domain acceptance remains separately tracked and is not implied by these checks.
- Per-requirement acceptance and known limitations are in the canonical catalogs; there are no orphan requirement IDs by design.

## CL-D01-003D validation update

`CL-WATER-FR-002`, `CL-WATER-FR-003`, and `CL-WATER-FR-004` have exploratory PoC evidence for index calculation, invalid/cloud masking, and observed pixel-area calculation. This does not constitute production acceptance: threshold accuracy is unvalidated and no lake-specific reference boundary was applied. See `evidence/CL-D01-003D.md`.

Historical comparison PoC evidence also exercises `CL-COMMON-FR-012` for two observations on a common valid grid. It is PoC-validated only, not production-implemented or scientifically accuracy-validated. See `evidence/CL-D01-003E.md`.

### CL-D01-003F Flood PoC status

The EOS-04 work provides limited PoC evidence, not production acceptance. The formal requirement status fields remain `Proposed`; the evidence below describes scope exercised by this experiment only.

| Requirement | Flood PoC evidence status | Scope and outstanding acceptance |
|---|---|---|
| CL-FLOOD-FR-001 | Partially PoC-validated | Authenticated acquisition and calibration of a fixed compatible baseline/event pair were exercised. Automatic suitable-scene selection and production connector behavior are not implemented. |
| CL-FLOOD-FR-002 | Exploratory PoC-validated | HH/HV low-backscatter change classes, area and uncertainty outputs were exercised; independent accuracy validation is **NOT_EXECUTED**. |
| CL-FLOOD-FR-003 | Not validated | Invalid, layover and shadow observations are masked, but there is no independently sourced permanent-water layer or validated permanent-water exclusion. |
| CL-FLOOD-FR-004 | Exploratory PoC-validated | Projected candidate pixel-area accounting and coverage were exercised; the reported area is not validated observed inundation and is not a production publication. |
| CL-FLOOD-FR-005 | Not implemented | Rainfall and terrain context were not acquired or analyzed. |
| CL-FLOOD-FR-006 | Partially PoC-validated | Two dates were compared on one aligned grid; there is no validated progression timeline or multi-event evaluation. |
| CL-FLOOD-FR-007–009 | Not implemented | Susceptibility, progression forecasting and infrastructure exposure were not implemented. |

The complete suite passed **42 tests** on 2026-12-12, but these deterministic tests do not establish classification accuracy. See [consolidated Flood evidence](../../evidence/CL-D01-003F.md).

### CL-D01-003G Heat PoC status

The fixed Landsat 8 and Sentinel-2 observations provide limited, exploratory PoC evidence only; all six formal requirements remain `Proposed` and are not production-implemented.

| Requirement | Heat PoC evidence status | Scope and outstanding acceptance |
|---|---|---|
| CL-HEAT-FR-001 | Partially PoC-validated | A bounded Landsat L2SP ST_B10/QA/uncertainty window acquisition and one Sentinel-2 B04/B08/SCL AOI read were exercised. Automatic provider selection, licensing review, and production connector behavior remain outstanding. |
| CL-HEAT-FR-002 | PoC-validated for conversion only | Product scale conversion was verified from metadata and existing Kelvin raster converted to Celsius once. Independent surface-temperature validation and production provenance workflow remain outstanding. |
| CL-HEAT-FR-003 | Exploratory PoC-validated | QA-masked land-only P90 relative hotspots were generated. Thresholds are not independently validated and do not describe health risk. |
| CL-HEAT-FR-004 | PoC-validated for NDVI calculation only | Scaled Sentinel-2 B04/B08 NDVI and SCL masking were tested and calculated on the 30 m thermal grid. Independent reference raster validation remains outstanding. |
| CL-HEAT-FR-005 | Exploratory PoC-validated | A descriptive P90-hot/P25-low-NDVI overlap was produced with a three-day acquisition difference. This does not establish causality. |
| CL-HEAT-FR-006 | Not implemented | No historical thermal comparison, trend, mitigation recommendation, or forecast is included. |

The full satellite suite passed **50 tests, 0 failed** on 2026-12-12. These tests verify deterministic code behavior only; they do not establish hotspot accuracy or health outcomes. See [consolidated Heat PoC evidence](../../evidence/CL-D01-003G.md).

### CL-D01-006D integrated foundation status

The earlier core diagnostic workflow is foundation evidence only. CL-D02-011 adds shared registrations, API route contracts, result adapters and frontend routes for Water, Flood, Heat and Atmosphere, but the current environment could not run the Compose stack. The current task therefore does not establish a domain end-to-end workflow or production acceptance. Water remains exploratory with corrected 16.0901% common coverage; Flood remains EXPLORATORY_ONLY with independent validation NOT_EXECUTED; Heat remains an exploratory surface-temperature overlay; Atmosphere remains exploratory AOT with only three common comparison cells and unresolved redistribution terms. The other five domains remain unimplemented. Authentication, jobs, artifact/findings/evidence and backend services remain foundation capabilities, while domain runtime integration is unverified. See [CL-D02-011 evidence](../../evidence/CL-D02-011.md).

### CL-D02-011 domain integration status

| Domain | Integration code status | Local real-data check | Workflow/production status |
|---|---|---|---|
| Water | Processor, API, result mapper and route registered | Cached real rasters reprocessed; 14,423 common cells, area conservation passed | No authenticated job/E2E run; exploratory, low 16.0901% comparison coverage |
| Flood | Processor, API, result mapper and route registered | Existing cached real EOS-04 analysis available; no rerun in this task | No authenticated job/E2E run; EXPLORATORY_ONLY; independent accuracy NOT_EXECUTED |
| Heat | Processor, API, result mapper and route registered | Cached real Landsat/Sentinel analysis results are documented in CL-D02-009 | No authenticated job/E2E run; EXPLORATORY_ONLY; polygon clipping yields a different denominator than the prior rectangular-window PoC |
| Atmosphere | Processor, API, result mapper and route registered | No local granule products available in this checkout; no new download | No authenticated job/E2E run; 3 common cells in recorded pair; no reliable trend; redistribution terms unresolved |

### CL-D02-011-R2 runtime verification

Authenticated Water, Flood, Heat and Atmosphere jobs completed and their findings, evidence and artifacts were retrieved with integrity checks. Browser sign-in returned to the requested routes on both local origins. This establishes `BATCH1_INTEGRATED` for the tested workflows; domain requirements remain exploratory and do not constitute operational or scientific validation. See [runtime evidence](../../evidence/CL-D02-011-R2.md).

### CL-D03-015 integrated runtime evidence

[Batch 2 acceptance](../../evidence/CL-D03-015.md) exercised authorized Nutrition
submissions, duplicate alerts, human menu review and artifact retrieval for
CL-NUTRITION-FR-001–008. Indian food classification remains
DOMAIN_CLASSIFICATION_NOT_VALIDATED. CL-ROADS-FR-001–007 received cached
attributed imagery, similarity, versioned human candidate review and artifact
checks. Live Mapillary access and automated defect detection remain unverified.
CL-INTELLIGENCE-FR-001–007 received scoped deterministic answers, citations,
report access checks and abstention. Local LLM inference remains unverified.
These are bounded runtime checks and do not establish full production acceptance.

### CL-D03-019 all-domain runtime acceptance

[Integrated evidence](../../evidence/CL-D03-019.md) covers authenticated
Sanitation, Education and Development jobs, reviews, source evidence and artifact
retrieval, together with the seven earlier domain workflows. The corresponding
CL-SANITATION-FR-001–003, CL-EDUCATION-FR-001–003 and
CL-DEVELOPMENT-FR-001–004 have bounded runtime evidence. Intelligence citations
were verified for the new domains. Human review, sparse coverage and source
limitations remain. Production scientific accuracy and full requirement
acceptance remain unvalidated.

### CL-D04-023 enhancement integration

[Runtime evidence](../../evidence/CL-D04-023.md) verifies bounded authenticated
workflows for all ten domains, private model ordering, review-only visual
suggestions and persisted scientific diagnostics. Production visual accuracy,
independent scientific validation and operational forecasting remain unverified.

### CL-D04-026 — UX acceptance

[Local runtime evidence](../../evidence/CL-D04-026.md) covers authenticated
navigation, responsive layouts, saved results, cached submissions and grounded
report access. Domain scientific and production accuracy statuses remain unchanged.

### CL-D05-027

[Release audit](../../evidence/CL-D05-027.md) records security, privacy,
accessibility and dependency checks. Public release acceptance remains open.

### CL-D05-027B

[Remediation evidence](../../evidence/CL-D05-027B.md) extends provider input validation, access isolation, dependency and accessibility checks. Release acceptance remains open. Domain science and accuracy claims are unchanged.

### CL-D05-027C

[Local release evidence](../../evidence/CL-D05-027C.md) covers authenticated access, processor capacity and expiry, packaged dependencies, cached analyses and supervised review boundaries. Public deployment, visual classification accuracy and formal accessibility remain unaccepted.

### CL-D05-028

[Final acceptance](../testing/final-acceptance-report.md) maps all ten workflows to their observed evidence and limits. [Reliability](../testing/reliability-validation.md) covers capacity, publication, recovery and fallback. [Local benchmarks](../testing/performance-benchmark.md) establish bounded measurements only. No change to scientific validation or public hosting status.
