# EOS-04 Flood analysis (exploratory PoC)

## Inputs and geometry

The PoC compares an EOS-04 MRS Level-2B baseline from 2024-05-22 with an event observation from 2024-06-25 over bbox `[94.85, 27.35, 94.98, 27.50]`. The selected source pair uses HH/HV, descending pass, right-looking geometry and RTC applied. The baseline's 17-day repeat-cycle relationship and incidence raster support similar geometry, but the provider did not supply a relative-orbit field and beam/sub-swath identifiers were unavailable. Do not treat orbit compatibility as proven.

All calibrated rasters were aligned on a 729 × 935, EPSG:32646 grid at 18 m. Pixel area is the affine determinant, 324 m². The geographic AOI contains 659,486 pixel centers within the snapped grid footprint; 22,129 other footprint pixels are separately labeled outside-AOI and excluded from area totals.

## Calibration and validity

For each polarization and acquisition, the EOS-04 product calibration metadata is applied using:

```text
Gamma0_linear = (DN² - IMAGE_NOISE_BIAS_pol) / 10^(Calibration_Constant_Gamma0_pol_dB / 10)
```

The source calibration constants and noise biases are stored per product in local acquisition metadata. Output Gamma0 is dimensionless linear power. Noise-bias subtraction can produce negative calibrated values; these remain preserved. Conversion to decibels is applied once and only for finite, valid, positive Gamma0 samples. No unsupported clipping or cosine incidence correction is used.

The Level-2B quality mask is interpreted as 128 = valid observation, 16 = layover, 64 = radar shadow, 0 = outside coverage. NoData, non-finite values, LIA sentinel values, invalid quality classes, nonpositive values needed for logarithms, and pixels outside the AOI remain unknown or excluded. Common validity requires both observations and required HH/HV channels. An exploratory 2° maximum local-incidence-angle difference is applied; this is a sensitivity parameter, not a universal threshold.

## Candidate classification

The PoC applies a validity-aware 3 × 3 median filter in dB, then pooled Otsu splits over the baseline/event samples for HH and HV. The recorded thresholds are HH **-13.5087 dB** and HV **-19.3570 dB**. A low-backscatter candidate requires both polarizations at or below their corresponding split. Candidate expansion and depletion require non-water-to-low-return and low-return-to-non-water transitions respectively. The selected HH-change cutoffs use the P95 absolute HH change among stable non-water candidates (**5.1628 dB**). Changes not meeting the cutoff remain unresolved; they are not forced into water or non-water.

Classification codes in `flood-classification.tif`:

| Code | Interpretation |
|---:|---|
| 0 | Unknown/invalid observation |
| 1 | Stable non-water candidate |
| 2 | Persistent low-backscatter candidate |
| 3 | Potential newly inundated area |
| 4 | Potential water loss |
| 5 | Low-backscatter expansion without required HH decrease (unresolved) |
| 6 | Low-backscatter depletion without required HH increase (unresolved) |
| 7 | Outside requested AOI |

## Recorded result

The exploratory selected result has 635,739 usable pixels and 23,747 unknown pixels inside the AOI. Class 3 contains 6,522 pixels (**2,113,128 m²**) and class 4 contains 928 pixels (**300,672 m²**). Unresolved transition classes total 7,537 pixels (**2,441,988 m²**). The full raster footprint is 681,615 pixels; inside AOI plus outside AOI reconciles to the footprint. The conservation identity for candidate state change passed: event minus baseline candidate area equals resolved expansion minus resolved depletion plus separately tracked unresolved transitions. Areas cover observed, valid cells only and are not extrapolated into unknown regions.

These values are not a measured flood extent. Otsu partitions are data-driven low/high backscatter classes, not water labels. Permanent water, wet soil, terrain/radar effects, shadow, land cover, and other low-return surfaces may resemble inundation. The AOI is not a validated floodplain polygon. Two observations alone do not establish flood cause or progression.

## Independent reference outcome

A real Copernicus GFM 20 m ensemble COG window was read and compared on the common AOI-valid region. Its observation was 2024-07-01, 132.06 hours after the EOS-04 event image; it had substantial product disagreement. GFM also excludes normally-water pixels and has its own masks and algorithm assumptions. Therefore these product-to-product scores are **not validated accuracy**, and independent accuracy validation is recorded as **NOT_EXECUTED**. The NRSC July 1 map covers Dibrugarh at district scale, but a rights-cleared GIS layer intersecting the exact AOI was not publicly obtained. See [CL-D01-003F-04B evidence](../../evidence/CL-D01-003F-04B.md).

## Status and reproducibility

Flood PoC status: **EXPLORATORY_ONLY**. No production detector, operational alert, forecast, causal attribution, or independently benchmarked accuracy is implemented. Detailed provider history, actual acquisitions, processing output, regression tests, and blockers are linked from [consolidated Flood evidence](../../evidence/CL-D01-003F.md).
