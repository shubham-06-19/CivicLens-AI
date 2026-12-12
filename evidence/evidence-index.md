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

## Model usage

See [`model-usage.csv`](model-usage.csv). An empty file with a header means no model usage has been recorded yet.
