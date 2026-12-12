# CL-D01-003F-02-GEOMETRY — EOS-04 geometry resolution

- **Date:** 2026-12-12
- **Lifecycle stage:** Flood data feasibility
- **Summary:** Searched the Dibrugarh AOI for EOS-04 MRS repeat-cycle baselines, compared LIA members to the saved event, and acquired a separate calibrated May 22 baseline.

## Execution evidence

| Command / operation | Outcome |
| --- | --- |
| Three authenticated `/data/search` calls, each bounded to the AOI and a five-day window | HTTP 200 for candidate windows around 2024-06-08, 2024-05-22 and 2024-05-05; one scene returned per window. |
| `experiments/satellite/flood_geometry_assessment.py` | Retrieved Band_Meta and LIA only for online May 22 and May 5 candidates; byte-range member responses HTTP 206; runtime 166.589 s. |
| `experiments/satellite/flood_baseline_replacement.py` | Acquired May 22 HH/HV, quality mask and LIA with HTTP 206 byte ranges; calibrated and aligned to event grid; runtime 110.058 s. |
| Raster/metadata validation | Original June 16 and June 25 outputs preserved; replacement outputs are 729 × 935, EPSG:32646, 18 m, identical grid; common valid pixels 681,433 / 681,615 (99.9733%). |
| `py_compile` and `git diff --check` | Passed. |

## Candidates and geometry

- **2024-06-08:** `E04_SAR_MRS_08JUN2024_160233753324_12790_STUC00ZTD_16467_6_DH_D_R_N27672_E095659`; catalogue says DH, descending, scene incidence 37.61494°, but `Online=N`. No product members were retrieved.
- **2024-05-22 (selected):** `E04_SAR_MRS_22MAY2024_143233755667_12533_STUC00ZTD_16054_6_DH_D_R_N27672_E095662`; Online=Y; MRS, HH/HV, descending, right-looking, RTC applied; incidence 37.77121°; ImagingOrbitNo 12533. All product checks passed.
- **2024-05-05:** `E04_SAR_MRS_05MAY2024_126233758808_12276_STUC00ZTD_15658_6_DH_D_R_N27672_E095657`; Online=Y; same reported mode/polarization/pass/look/RTC checks; incidence 37.67252°; ImagingOrbitNo 12276.
- The event's small Band_Meta member confirmed ImagingOrbitNo 13047 (no event raster was downloaded again). May 22 is 34 days/two 17-day cycles earlier, with orbit-number difference 514 (=2 × 257); May 5 is 51 days/three cycles earlier, difference 771 (=3 × 257). This supports repeat-track compatibility but is a derived repeat-cycle diagnostic; the catalogue does not expose a relative-orbit field.
- BeamNumber1–8 are `-9999` and no sub-swath identifier was present. Incidence-angle diagnostics are exploratory, not universal acceptance thresholds.

## Incidence-angle comparison on event grid

Using the candidate quality mask and event quality class 128, May 22 has 681,433 common valid pixels (99.9733% of the grid): mean signed difference +0.05043°, mean absolute difference 0.14388°, median absolute 0.07332°, P95 absolute 0.50634°, maximum absolute 4.76938°. Pixels within 1°, 2° and 3°: 99.0809%, 99.9390% and 99.9944%.

May 5 had 681,444 angle-comparable pixels before its quality mask was acquired: mean signed +0.02015°, mean absolute 0.15620°, median absolute 0.07528°, P95 0.56818°, maximum 6.28132°. Within 1°, 2° and 3°: 98.7327%, 99.8854% and 99.9806%. May 22 was selected for its closer incidence distribution and shorter pre-event interval.

## Calibrated replacement and limitations

- Formula reused: `(DN² - IMAGE_NOISE_BIAS_pol) / 10^(Calibration_Constant_Gamma0_pol_dB / 10)`. May 22 Gamma0 constants are 67.655 dB for HH/HV; noise biases are 16258.068 HH and 12451.634 HV. Outputs are dimensionless linear Gamma0.
- May 22 statistics: HH min -0.0022707, max 68.48356, mean 0.195459, median 0.137749, P05 0.012964, P95 0.488458; HV min -0.0020021, max 3.286770, mean 0.036345, median 0.028857, P05 0.001673, P95 0.093358. Each has 681,437 valid and 178 invalid pixels.
- Quality classes: 128 valid=681,437; 16 layover=172; 64 shadow=6. The common valid comparison count includes both observations' HH/HV masks plus valid quality class and LIA.
- Replacement outputs are `replacement-20240522-hh.tif`, `replacement-20240522-hv.tif`, `replacement-20240522-quality-mask.tif`, `replacement-20240522-lia.tif`, and `replacement-20240522-metadata.json` under ignored `experiments/satellite/output/flood/rasters/`. Original files were preserved.
- Selected member compressed payload was 783,262,659 bytes; range transfers 783,357,717 bytes; output TIFFs total 4,851,542 bytes. Candidate angle-only screening read 844,628,345 compressed LIA bytes across May 22 and May 5.
- No flood segmentation or causal flood interpretation was performed. The 2024 event dates are metadata/context only; flood extent still needs independent reference validation. Relative orbit is not a provider field, and explicit beam/sub-swath IDs were absent.
- No model-usage row was added; no separate model/provider execution metadata was available for this experiment.
