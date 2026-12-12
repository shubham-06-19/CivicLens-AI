# Feasibility test plan

Purpose: resolve the highest-risk technical, data, policy, and resource assumptions before committing to implementation. This plan defines experiments only; no provider API, Docker daemon, model, or data archive has been tested by this document.

| ID | Question / hypothesis | Experiment | Evidence and pass gate | Constraints / status |
|---|---|---|---|---|
| CL-FEAS-001 | Can an approved satellite catalog provide a suitable small-AOI optical scene under acceptable terms? | Compare candidate official catalog APIs; inspect licensing and run a metadata search for selected AOI/date. | Save provider/terms references, search query, returned asset IDs/dates/coverage and latency; gate: terms permit intended processing/display and a candidate asset exists. | No API availability claimed; do not download large archives. Planned. |
| CL-FEAS-002 | Can one real image asset be retrieved and processed on ARM64 within resource bounds? | Acquire the smallest suitable asset/window; measure transfer, disk, CPU/RAM and processing time. | Dated run log, asset provenance/checksum and measurements; gate: repeatable bounded run on declared environment. | Docker daemon currently reported inaccessible; use no unapproved system install. Planned. |
| CL-FEAS-003 | Does NDWI/MNDWI with cloud masking estimate water area acceptably for the selected scene? | Compute from documented product bands/scales, compare with a reviewed reference polygon, test thresholds and masks. | Raster outputs, valid-pixel fraction, area error, method parameters; agree numeric threshold before calling pass. | Only surface extent, not volume/quality/groundwater. Planned. |
| CL-FEAS-004 | Can metadata, raster output and findings persist with sufficient provenance? | Prototype schema/API contract and round-trip source/method/version/evidence metadata. | Provenance completeness report and repeat query; gate: required lineage fields survive round trip. | Storage stack remains proposed. Planned. |
| CL-FEAS-005 | Can a reproducible ARM64 container workflow run the slice? | Resolve Docker access or select an approved ARM64 runtime environment and build minimal service containers. | Image architecture, pinned versions, clean build/run log and resource profile. | Docker socket blocked; Java 21/Python 3.12/Node 24 remain proposals. Planned. |
| CL-FEAS-006 | Can thermal product scale factors and units be applied correctly? | Independently calculate sample pixels from official product metadata and compare with processor output. | Product/version references, equations, sample values and unit check. | No LST means air-temperature or individual-stress inference. Planned. |
| CL-FEAS-007 | Is a local CPU inference runtime feasible and allowed? | First verify official eligibility and licenses; then compare a small candidate runtime/model only if authorized, measuring latency/RAM/quality. | Rules reference, model license, model/run metadata and benchmark. | No model download before approval and test sizing; eligibility unresolved. Planned. |
| CL-FEAS-008 | Are street imagery access and reuse suitable for Roads? | Review official provider documentation, API terms, AOI coverage, dates, quality, display/caching conditions. | Terms/version, coverage query, permitted use record, sample IDs if available. | No Google scraping; do not assert Mapillary/KartaView availability. Planned. |
| CL-FEAS-009 | Can authorized meal images be analyzed without sensitive child data? | Use synthetic/non-identifying images to evaluate visible-category classification, menu comparison, and duplicate detection. | Dataset/license manifest, per-class results, privacy screening and review outcomes. | No child photos; no inference of consumption, safety, exact nutrition, or children served. Planned. |

## Execution controls

- Keep AOI, dates, and asset size small; avoid bulk downloads.
- Record command, machine/runtime, input provenance/license, output, resource use, limitation and actual model metadata if reliably available.
- Set numeric acceptance thresholds before observing results; do not choose thresholds afterward to fit an outcome.
- Stop an experiment on licensing uncertainty, sensitive-data exposure, runaway resource use, or unverified paid dependency.
- Update the risk register and requirement status after each experiment; proposed status changes to validated only with linked evidence.
