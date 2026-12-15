# CL-D02-010 Atmospheric Intelligence traceability

This record distinguishes domain PoC validation from app integration and production acceptance.

| Capability | Status | Evidence / acceptance gap |
|---|---|---|
| Public real atmospheric source access | POC_VALIDATED | S5P-PAL STAC search and two actual AER_OT granule downloads recorded in experiments/atmosphere/source-manifest.json. Product reuse/redistribution rights remain unresolved. |
| AOT parsing, units and wavelengths | POC_VALIDATED | NetCDF-4 parser reads actual 494 nm AOT values, QA, flags, precision and geolocation. AOT is dimensionless and is not a gas column, surface PM or AQI. |
| Quality masking and unknown preservation | POC_VALIDATED_WITH_LIMITATIONS | Product qa_value is all fill in selected granules; exact documented processing_quality_flags == 0 fallback was used. Coverage is sparse. |
| Geospatial aggregation and artifacts | POC_VALIDATED | Local EPSG:32643 5 km grid, GeoTIFF, GeoJSON, JSON, PNG and change raster generated. |
| Relative aerosol hotspot | EXPLORATORY_ONLY | Top quartile of valid grid means; no health-risk or independent accuracy claim. |
| Historical comparison | EXPLORATORY_ONLY | Same product/wavelength, 16-day interval; only 3 common valid grid cells (0.46% coverage). No trend inference. |
| Sentinel-5P NO2/SO2/CO/O3/AAI | NOT_IMPLEMENTED | No real product download/processing in this task; authenticated Copernicus Data Space operation remains to be configured. |
| CAMS PM2.5/PM10 | NOT_IMPLEMENTED | Account, accepted dataset terms and API credentials are required; no query/download. Any results must be labelled model-derived. |
| INSAT-3DS fog/smoke | NOT_ASSESSED | Optional provider was not investigated. |
| AQI and street-level exposure | NOT_IMPLEMENTED | AOT cannot support either. Unsupported product requests are rejected. |
| Backend domain request and durable job submission | INTEGRATION_CODE_PRESENT_RUNTIME_NOT_VERIFIED | Shared API enum, Atmosphere route, processor registry and result mapper are wired in CL-D02-011; Docker unavailability prevented a running job. |
| Artifact, evidence and finding persistence | INTEGRATION_CODE_PRESENT_RUNTIME_NOT_VERIFIED | Domain mapper converts the module finding and source provenance to generic transactional result persistence; no callback was exercised against PostgreSQL in this task. |
| Frontend dashboard | ROUTED_BUILD_VERIFIED_RUNTIME_NOT_VERIFIED | Shared route/navigation is wired and frontend typecheck/tests/build passed; no authenticated browser session was run. |
| Production validation | NOT_COMPLETE | No full Compose run, live authenticated analysis job, independent accuracy assessment, license clearance, CAMS/INSAT feed, or production deployment test. |
