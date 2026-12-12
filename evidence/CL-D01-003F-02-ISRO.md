# CL-D01-003F-02-ISRO — EOS-04 acquisition record

- **Lifecycle stage:** Flood data feasibility
- **Date:** 2026-12-12
- **Summary:** Authenticated range retrieval of selected Bhoonidhi EOS-04 Level-2B product members; calibrated, cropped, and aligned baseline/event radar rasters for the Assam AOI.

## Changes

- Added `experiments/satellite/bhoonidhi_client.py` for in-memory authentication, rate-limited range requests, ZIP inventory, and streaming selected-member extraction.
- Added `experiments/satellite/flood_raster_acquisition.py` for product metadata inspection, Gamma0 calibration, cropping, alignment, and metadata/statistics output.
- Corrected source LIA NoData `-2` to output NoData `-9999` before the same-grid alignment fast path; repaired the existing ignored LIA outputs accordingly.

## Commands and outcomes

| Command or check | Outcome | Evidence / notes |
| --- | --- | --- |
| `.venv/bin/python experiments/satellite/flood_raster_acquisition.py` | Passed | Actual HTTP 206 byte-range retrieval; 237.498 seconds; selected compressed member payload 1,572,676,335 bytes; no credentials or tokens logged. |
| `.venv/bin/python` output validation | Passed | Eight rasters readable, nonempty, aligned to 729 × 935, EPSG:32646, 18 m; quality classes preserved; LIA NoData sentinels absent; common valid coverage 641,460 / 681,615 pixels (94.1088%). |
| `PYTHONPYCACHEPREFIX=/tmp/civiclens-pycache .venv/bin/python -m py_compile experiments/satellite/bhoonidhi_client.py experiments/satellite/flood_raster_acquisition.py` | Passed | Both acquisition modules compile. |
| `git diff --check` | Passed | No whitespace errors in tracked changes. |
| `git check-ignore -v .env` and `git check-ignore -v experiments/satellite/output/flood/rasters/metadata.json` | Passed | `.env` and generated flood outputs are ignored. |

## Observations and limitations

- Baseline: `E04_SAR_MRS_16JUN2024_168234328199_12911_STUC00ZTD_16658_6_DH_D_R_N27672_E094256`, 2024-06-16. Event: `E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655`, 2024-06-25.
- Product metadata identifies MRS, HH/HV, descending, right-looking, and RTC applied. Relative orbit was unavailable.
- The documented Level-2B Gamma0 conversion used was `(DN² - IMAGE_NOISE_BIAS_pol) / 10^(Calibration_Constant_Gamma0_pol_dB / 10)`. Product constants were read from each product's Band_Meta; no Sentinel-1 constants were reused. Outputs are dimensionless linear Gamma0. Noise-bias correction can yield small negative values; these were retained.
- Gamma0 calibration constants (dB) were 67.654 baseline and 67.652 event for HH/HV. Noise biases: baseline HH 14636.040, HV 12289.379; event HH 14982.754, HV 11938.710.
- Mean incidence angle over common valid pixels: 31.7605° baseline and 42.4918° event, a 10.7313° difference. Despite matching polarization, mode, pass and look direction, this and missing relative-orbit metadata limit direct temporal comparability. Do not infer inundation without further geometry assessment and validation data.
- Selected-member retrieval required streaming the deflated TIFF members because they are compressed inside the product ZIP; the complete product ZIPs were not saved. Generated rasters and metadata remain ignored local outputs.
- Model usage was not separately available as auditable session metadata; no model-usage row was added.
