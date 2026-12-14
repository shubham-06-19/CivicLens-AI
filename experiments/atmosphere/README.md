# Atmosphere PoC

This is an isolated, exploratory TROPOMI AER_OT analysis. It is not a surface-air-quality, AQI, or exposure product.

## Verified source and access

- Provider/API: [S5P-PAL STAC catalogue](https://data-portal.s5p-pal.com/api/s5p-l2), search at /search.
- Collection: L2__AER_OT (Sentinel-5P/TROPOMI Aerosol Optical Thickness).
- Actual access: catalogue and product download succeeded over HTTPS without authentication.
- Search AOI: MMR envelope [72.35, 18.45, 73.55, 19.55]; each request covered one UTC day, with at most 10 results.
- Acquired products: October 1 and 17, 2025; IDs, orbit, file sizes, SHA-256, and times are in source-manifest.json.
- Product format: NetCDF-4, 4,172 × 450 (baseline) and 4,173 × 450 (event) scanline/ground-pixel arrays; fifth wavelength band selected at 494 nm; AOT variable is float32, units attribute 1, and no scale/offset conversion is applied.
- Native spatial sampling: 5.6 × 3.6 km for post-2019 UVN footprints as documented in the [AOT product manual](https://data-portal.s5p-pal.com/product-docs/aot/s5p_aot_pum_v2.2.0_signed.pdf). The PoC aggregates valid pixel centres into EPSG:32643 5 km cells; this is not a finer-resolution retrieval.
- AOT is dimensionless aerosol optical thickness. It responds to both natural and anthropogenic aerosol; it is not a pollutant-specific mass concentration.

The S5P-PAL portal describes its files as modified Copernicus Sentinel data and displays “all rights reserved”. Underlying Sentinel data are open under the Copernicus legal notice, but that does not by itself settle redistribution rights for S5P-PAL derived products. Keep raw and generated files local until reuse and redistribution terms are clarified.

## Quality and analytical policy

The selected 2025 granules contain qa_value arrays filled entirely with NaN (qa_value_available_pixels=0). The product manual recommends qa_value > 0.5; that rule is used whenever the value exists. For these actual granules the code uses the documented processing_quality_flags fallback and accepts only exact value 0 (“success”, no failure or warning); values such as 65 (radiance-missing plus cloud filter) and warning-bearing flags are invalid. It does not replace missing QA with a guessed quality value.

AOI pixels with missing values/geolocation, product fill values, or a nonzero processing flag remain unknown. Valid source pixels are averaged into occupied 5 km cells; unoccupied cells stay NoData. The relative hotspot mask is the upper quartile of valid regional cell means. It is an exploratory relative layer, not a validated health-risk classification.

The October 1/17 pair has a matching AER_OT product and 494 nm wavelength; catalogue orbit numbers differ by 227 and pass times are similar. Actual common valid coverage is only 3 cells (0.46% of the 650-cell regional grid), so the computed difference is descriptive and is not a meaningful regional trend. AOT differences cannot be interpreted as ground-level PM or attributed to causes from this pair.

## Actual run

The local output is ignored under output/:

- output/analysis/observation-a/aot-494nm.tif
- output/analysis/observation-a/relative-aerosol-hotspots.tif
- output/analysis/observation-a/relative-aerosol-hotspots.geojson
- output/analysis/observation-a/aot-preview.png
- output/analysis/observation-a/analysis.json
- output/analysis/observation-b/aot-494nm.tif
- output/analysis/observation-b/relative-aerosol-hotspots.tif
- output/analysis/observation-b/relative-aerosol-hotspots.geojson
- output/analysis/observation-b/aot-change.tif
- output/analysis/observation-b/aot-preview.png
- output/analysis/observation-b/analysis.json

The baseline yielded 4 valid source pixels / 243 AOI pixels (1.65%) and 4 valid grid cells. The October 17 observation yielded 143 / 245 (58.37%) and 143 / 650 grid cells (22%). Event 494 nm AOT grid-cell statistics (unit 1): min 0.3406, max 0.8120, mean 0.5151, median 0.4991, p95 0.7234. The median product precision over valid source pixels was 0.4203 for the event observation and 0.4907 for baseline. The exploratory upper-quartile threshold was 0.5804 for 36 cells.

On the 3 common cells, October 17 minus October 1 mean difference was -0.1494 and median difference -0.1702. The final local rerun completed in 1.954 seconds. This low-coverage difference is not an air-quality trend.

## Reproduce

Use the isolated Python 3.9 PoC environment; this does not change host Python or production processor dependencies.

    python3 -m venv experiments/atmosphere/.venv
    experiments/atmosphere/.venv/bin/python -m pip install -r experiments/atmosphere/requirements.txt
    experiments/atmosphere/.venv/bin/python experiments/atmosphere/acquire.py --dates 2025-10-01 2025-10-17
    PYTHONPATH=processor experiments/atmosphere/.venv/bin/python experiments/atmosphere/analyze.py
    PYTHONPATH=processor experiments/atmosphere/.venv/bin/python -m pytest processor/tests/unit/test_atmosphere.py -q

Acquisition is bounded to two requested days and ten STAC results per day, with a 150 MB product-size ceiling. The checked-in source manifest records hashes, not download URLs.

## Not available or not validated

- NO2, SO2, CO, O3 and AAI: no real product was acquired or analyzed in this task. Copernicus Data Space requires user registration for EO data downloads; no authenticated product operation was performed.
- CAMS PM2.5/PM10: no API query or download was performed. Atmosphere Data Store requires an account, accepted dataset terms, and API credentials. CAMS values must be labelled model-derived.
- INSAT-3DS/MOSDAC: optional product was not assessed.
- No AQI, street-scale interpolation, source attribution, independent accuracy assessment, or production-grade historical trend.
- Main Compose integration was not run: Docker socket was unavailable in this execution environment. No service stack was stopped or modified.

## Shared integration required (not changed here)

This branch owns only the domain implementation. Integration must review and apply:

1. processor/app/main.py: import and call register_atmosphere_processors(registry, store) after creating the shared registry and artifact store.
2. processor/requirements.txt: add and validate a Python 3.12-compatible netCDF4 dependency, then rebuild the processor image. The local 3.9 test used netCDF4 1.6.5; it does not validate the 3.12 container pin.
3. backend/src/main/java/ai/civiclens/processor/ProcessorExecutionCoordinator.java: replace unconditional diagnosticOnly result handling for Atmosphere and map its artifacts, evidence provenance, finding geometry/properties, coverage, and uncertainty into the generic ResultPersistenceService contract.
4. docs/api/openapi-v1.yaml: review/version the public /atmosphere/analyses request and add atmosphere to the analysis domain enum.
5. frontend/src/main.tsx and frontend/src/layouts/AppShell.tsx: register the Atmosphere route and navigation entry. The dashboard component is implemented but intentionally not globally routed in this branch.
6. Migration: no Atmosphere-specific table was necessary for this PoC; generic jobs, artifacts, evidence, and findings are used. If future persistent domain tables are required, allocate the currently unused V190–V199 band through the integration owner before adding a migration.

The shared processor dispatcher and result persistence are currently diagnostic-specific, and the public contract/router do not yet expose Atmosphere. Therefore this branch does not claim an integrated application workflow.
