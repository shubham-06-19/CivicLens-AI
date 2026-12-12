# Use cases

Use cases are proposed workflows. External providers and deployment services must be verified before implementation.

## UC-01 — Map water extent over time (P0)

An authorized analyst selects an area and dates. The system discovers and acquires suitable imagery, records source and processing provenance, masks invalid/cloud pixels, computes water index and observed extent, persists outputs, and shows the layer and comparison on a map. The analyst can inspect evidence and limitations. Failure to acquire or process must be visible and must not publish an unsupported result.

## UC-02 — Review a flood event (P0)

An analyst chooses a time and area. The system compares suitable satellite event and baseline observations, estimates observed inundation while accounting for known permanent water, and presents observed extent separately from historical susceptibility or experimental progression. Results include acquisition dates, uncertainty, limitations, and contextual infrastructure overlays. It does not assert a validated advance forecast.

## UC-03 — Identify a heat/vegetation concern (P0)

An analyst selects an area and historical window. The system retrieves thermal imagery, applies product scale factors and masks, derives land surface temperature and vegetation indices, identifies relative hot/low-vegetation overlap, and displays time-stamped layers and evidence-supported mitigation options. It does not describe the output as air temperature or individual heat stress.

## UC-04 — Review meal-service evidence (P0)

An authorized administrator registers an institution, records a declared menu/service, and uploads authorized non-identifying meal evidence. The system detects visible categories and image reuse, compares visible items with declared items, flags missing/insufficient evidence, and routes discrepancies for human review. It does not infer consumption, food safety, nutrition values, or child counts.

## UC-05 — Explain a finding (P0)

An authorized user asks a question about stored observations. The intelligence layer retrieves records using controlled tools, returns a bounded explanation with source references and uncertainty, and declines or qualifies questions lacking evidence. It cannot create new measurements or allegations.

## UC-06 — Inspect road imagery (P1)

An analyst selects an area. The system discovers approved street-imagery coverage, assesses dates and quality, detects candidate defects, associates candidates with road segments, consolidates likely duplicates, and displays source imagery and confidence. Provider availability, licensing, and access are preconditions to implementation.

## UC-07 — Review sanitation concern (P1)

An authorized reviewer views an approved street-imagery or uploaded-photo observation with location, date, source, and method, then records an inspection disposition. Upload permissions and retention rules apply.

## UC-08 — Compare education facility evidence (P1)

An authorized reviewer views a finding from authorized facility photographs against declared facility information and records review status. The system reports only supported visible defects.

## UC-09 — Compare development progress (P1)

An analyst compares historical satellite or approved ground imagery for the same area against declared milestones. Significant visible changes and source dates are shown; the system does not certify structural integrity or exact completion percentage.

## UC-10 — Operate an analysis job (Common)

An operator starts or observes an acquisition/analysis job, views queued/running/succeeded/failed state and bounded progress, inspects a safe failure reason, and retries idempotently where supported. Audit and evidence lineage remain intact.
