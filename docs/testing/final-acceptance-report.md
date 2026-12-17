# Final local acceptance · CL-D05-028

**FEATURE_FROZEN** for authenticated local Compose. The private Qwen overlay was checked separately from the base deployment. Visual inference remained disabled. All ten routes and the dashboard were accessed as an authenticated analyst. Checks used owner-scoped records and separate viewer accounts. The isolated test realm granted reviewer roles only for scripted review tests. Scripted reviews verify software behavior and do not establish real-world conditions.

| Domain and objective | Required inputs and actual source | Evidence, human decision and limit | Result |
| --- | --- | --- | --- |
| Water Bodies · compare surface water | Powai boundary and dates, Sentinel-2 L2A | View masks and comparable area. Threshold-sensitive, unknown pixels excluded, no exclusive lake attribution | PASS saved comparison and browser display |
| Flood Monitoring · inspect potential inundation | Dibrugarh AOI, calibrated EOS-04 May 22 and June 25 2024 | Inspect changes and coverage. Exploratory candidates only, independent accuracy unvalidated, no forecasting | PASS fresh cached job and saved display |
| Urban Heat · locate relatively hot surfaces | Powai, March 2025 Landsat L2SP and Sentinel-2 | Inspect thermal and vegetation maps. Three-day mismatch, surface temperature only, no health diagnosis | PASS fresh cached job and saved display |
| Atmosphere · inspect regional aerosol conditions | Mumbai region, S5P-PAL AER_OT dates and QA | Compare observations and inspect uncertainty. Three common cells cannot support trend claims. No PM or AQI conversion | PASS saved result and browser display |
| Road Conditions · review streets | Coordinates, time range and 20 attributed Mapillary photographs | Verify provenance and artifacts, persist candidate box, reject stale review. Human review required | PASS isolated fresh cached run and authenticated browser image |
| School Meals · compare declared menu | Test institution, date, menu, two attributed Commons food photos plus repeat | Exact duplicate alert, reviewer comparison, two artifacts, abstention on recognition. No consumption or nutrition inference | PASS three isolated submissions |
| Sanitation · review visible conditions | Authorized dated Mapillary image, coordinates and attribution | Idempotent receipt, image integrity, uncertain reviewer decision. No automatic waste classification | PASS fresh isolated submission |
| School Facilities · inspect visible conditions | Test facility, authorized CC0 classroom photograph, separate privacy approval | Scoped photo, persisted review and denied viewer job access. No structural or compliance inference | PASS fresh isolated inspection |
| Development · inspect change | Powai project, milestone and two Sentinel-2 observations | Saved exploratory change and eight artifacts. Reviewer must interpret spectral differences, which cannot prove construction or completion | PASS saved inspection only |
| Ask CivicLens · understand evidence | Authorized areas and questions over persisted findings | Two-domain deterministic citations, prediction abstention, three live local ordering queries and browser preview/download match. Verify against cited observations | PASS base and Qwen |

The saved-results check verified 60 artifact sizes and SHA-256 digests plus cross-user denial across nine producing domains. The viewer cannot create an area and invalid tokens and geometry were rejected. Browser checks covered 33 route/width combinations with no reported axe violations for the selected rules or horizontal overflow. Keyboard Escape restored focus. Formal accessibility and manual assistive technology review remain incomplete.

## Decision

- **Release blockers** — none observed within the bounded local profile. No publication approval.
- **Accepted limitations** — externally supplied observations, disabled visual suggestions and embeddings, private optional language model, coordinate-only map, limited sample sizes, incomplete manual accessibility and image scanning. Eleven historical failed jobs existed before this run. No claim of universal historical success.
- **Post-hackathon improvements** — revise legacy integration scripts to choose the active model profile and discover saved IDs, investigate binary compatibility warnings, profile larger evidence lists, defer additional map imports and test recovery during native computation.

See [measurements](performance-benchmark.md), [reliability](reliability-validation.md) and [packaging handoff](../release/clean-install-readiness.md).
