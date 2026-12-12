# Satellite catalogue feasibility — CL-D01-003B

**Result: PASSED for bounded catalogue discovery.** A real anonymous Earth Search STAC query returned five Sentinel-2 Level-2A scenes for the requested Powai bbox and date range. This does not validate raster acquisition or water analysis.

| Field | Observed |
|---|---|
| Endpoint/provider | `https://earth-search.aws.element84.com/v1` / Earth Search (Element 84) |
| Collection | `sentinel-2-l2a` |
| AOI | `[72.895, 19.115, 72.925, 19.140]` (west,south,east,north) |
| Dates | 2025-01-01 to 2025-03-31 UTC |
| Cloud threshold / maximum | 20% / 5 |
| Results | 5; all have `green` (EO band B03), `nir` (B08), and `scl` assets |
| Auth | No authentication used for catalogue search |
| Duration | Query command completed in approximately 7 seconds, measured by tool wall time; not a controlled benchmark |
| Result JSON | `experiments/satellite/output/catalogue-results.json` (ignored local output) |
| Reproducibility manifest | `datasets/manifests/satellite-sources.json` |

## Actual scenes

| Scene ID | Observation UTC | Cloud cover |
|---|---|---:|
| S2B_43QBB_20250327_0_L2A | 2025-03-27 05:53:43.077 | 4.22195% |
| S2C_43QBB_20250322_0_L2A | 2025-03-22 05:54:03.900 | 0.013653% |
| S2B_43QBB_20250317_0_L2A | 2025-03-17 05:53:43.108 | 9.30126% |
| S2A_43QBB_20250314_0_L2A | 2025-03-14 05:53:53.367 | 0.003105% |
| S2C_43QBB_20250312_0_L2A | 2025-03-12 05:54:03.670 | 0.00081% |

## Limitations

The actual search ran against the Earth Search v1 endpoint. Collection items expose COG asset metadata, including scale/offset on the B03/B08 assets, and the scene-classification asset. No raster bytes were read or downloaded. Provider/API licensing and redistribution should be reviewed before acquiring/displaying imagery; this result file is metadata only. The local Python SSL module continues to emit urllib3's LibreSSL warning, although the real HTTPS query succeeded. Tests use mocked items only for unit coverage; the five-scene result above is from the actual external catalogue.
