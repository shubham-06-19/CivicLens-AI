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

## Model usage

See [`model-usage.csv`](model-usage.csv). An empty file with a header means no model usage has been recorded yet.
