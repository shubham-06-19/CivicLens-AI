# Acceptance criteria and validation baseline

This file defines cross-cutting acceptance gates and the canonical approach to acceptance. Per-requirement criteria, dependencies, limitations, validation method, and status are recorded in the functional and non-functional catalogs. No criterion has passed yet because production implementation has not started.

## Requirement record rule

Every requirement has a stable ID, domain, description, priority, dependencies, acceptance criteria, validation method, known limitations, and status. In the functional catalog, dependency aliases such as `COMMON-004` mean `CL-COMMON-FR-004`; `COMMON-NFR-014` means `CL-COMMON-NFR-014`. Domain aliases follow the same rule, for example `WATER-003` means `CL-WATER-FR-003`.

## Global release acceptance gates

1. **Evidence lineage:** every finding resolves to source evidence, observation date, method/parameters, implementation/model version, uncertainty, and limitations.
2. **No unsupported claims:** no forecast, allegation, measurement, or service conclusion may be represented without supporting data and the relevant validation evidence.
3. **Security and privacy:** role checks, upload authorization, secret handling, audit behavior, retention/deletion and sensitive-image safeguards pass the applicable tests.
4. **Reproducibility:** documented clean setup succeeds on ARM64-compatible infrastructure without a mandatory paid API; versions and configuration are recorded.
5. **Failure behavior:** provider outages, no-data conditions, invalid inputs, and processing failures are visible and cannot silently publish stale or incomplete outputs.
6. **Human review:** candidate findings and discrepancies expose an authorized review path and preserve original automated output and reviewer disposition.
7. **Map/report clarity:** map layers and reports show dates, units, methods, evidence references, uncertainty, and limitations.
8. **Resource bounds:** representative small-area work completes within an agreed measured CPU/RAM budget on declared hardware; concurrency is bounded.

## P0 vertical-slice acceptance

The Water slice is accepted only when an authorized user can choose an AOI/date; a verified connector retrieves a real, licensed image; cloud/invalid pixels are masked; NDWI/MNDWI and water area are computed with documented bands, scale, CRS, units, and software version; evidence and provenance persist; a stable API publishes observations; and a map displays the dated layer and comparison. Include a no-data/error path, reference-area comparison, audit event, and a reproducible ARM64 run. Provider access and numeric accuracy thresholds must be established in feasibility before implementation is called accepted.

## Acceptance evidence format

For each executed criterion, record requirement ID, environment, input/reference data provenance, exact command or user workflow, expected result, observed result, artifact link, reviewer, and date. Keep model/runtime and reasoning metadata only when reliably exposed. A planned test is not a passed test; a proposed criterion is not evidence of product capability.
