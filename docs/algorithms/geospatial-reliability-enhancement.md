# Geospatial reliability enhancement

## Scope and interpretation

The five existing processors retain their analytical outputs and exploratory labels. The changes add screening, diagnostics and bounded selection. None establishes independently validated accuracy.

| Domain | Method and limits |
| --- | --- |
| Water | Apply explicit per-band scale and offset in float64. Treat cancellation at float64 arithmetic precision as zero, reject negative reflectance and denominators at or below float32 epsilon, and retain SCL and NoData exclusions. Shortlist up to four dates, preferring footprint overlap and scene cloud metadata, then select the pair with the largest measured common valid area. The shortlist can miss better scenes. No unknown area is extrapolated. |
| Flood | Keep EOS-04 Gamma0 calibration, local incidence screening, HH/HV thresholds and unknown classes. A separate four-connected support mask flags potential new candidates in components of at least nine pixels. Persistent low backscatter is a candidate, not proof of permanent water. Isolated and unresolved transitions remain visible. Threshold and component sizes are exploratory. |
| Heat | Use QA and uncertainty screening, exclude QA water from the land hotspot population, apply each optical band's declared calibration once, and exclude invalid source values during aggregation. Report percentile sensitivity, Jaccard overlap and vegetation coverage. The grid is 30 m and does not imply native 30 m thermal detail. Surface temperature does not establish air temperature, exposure or health risk. |
| Atmosphere | Require valid QA range or documented success flags when QA is absent. Check grid, wavelength and units before comparison. Suppress aggregate change summaries below 10 common cells or 10% grid coverage. These are conservative exploratory screening rules, not validated trend thresholds. AOT is a column optical property, not surface PM or AQI. |
| Development | Retain NDBI/NDVI and SCL screening. Report per-date and common coverage, index bounds, candidate neighborhood support and threshold Jaccard. The 3×3 neighborhood diagnostic requires three candidates including the center. Spectral change can reflect soil, moisture or season and does not verify construction or completion. |

## Same-input comparisons

The frozen baseline is `c669dad476d1fabc92b2a2d09555cb58a7183f15`. Results use the cached real Powai, Dibrugarh and Mumbai-region observations except Development, whose two bounded Sentinel-2 windows were fetched from Earth Search. No independent accuracy labels were available.

- Water, March 12 and 22: baseline and enhanced both had 14,337 and 17,950 valid pixels, with 1,700 and 3,500 m² water respectively. Common coverage was 13,916 pixels (15.5245% of raster footprint), with 1,800 m² net change and conservation passing. Previously saved PoC outputs used a different footprint/mask, so their values are not directly comparable. The new selection policy was unit-tested and was not evaluated against a wider live scene catalogue.
- Flood, May 22 and June 25: the existing 6,522 potential-new pixels (2,113,128 m²) remain unchanged. Of these, 4,895 pixels (1,585,980 m²) have the selected spatial support and 1,627 (527,148 m²) are isolated or small. There were 22,997 persistent candidates and 7,537 unresolved transitions. Usable coverage was 635,739 pixels, 96.3992% of AOI pixels. Relative orbit remains unverified. Independent accuracy validation remains NOT_EXECUTED.
- Heat, March 9 thermal and March 12 optical: on identical inputs the baseline and enhanced P90 threshold was 44.8362 °C, with 890 hotspot pixels and 239 hot/low-vegetation pixels. P85/P95 had 1,335/445 hotspot pixels and Jaccard 0.667/0.500 against P90. Common vegetation/thermal land coverage was 2,670 of 8,897 land pixels. The older saved PoC reported 277 hotspots at 47.1731 °C using a different footprint/population; it is not a like-for-like baseline. No second compatible thermal observation was acquired.
- Atmosphere, October 1 and 17: 4 and 143 of 650 grid cells were valid individually. Both methods found only three common cells (0.4615%). The baseline emitted a mean difference of -0.149401; the enhanced summary abstains. Pixel differences remain available with an insufficient-support tag and are not a trend.
- Development, March 12 and 22: baseline and enhanced class counts matched on the same acquired windows. There were 5,813 common valid pixels, 16,023 unknown inside the AOI and 724 outside. Ten built-up candidates at threshold 0.10 had no support under the neighborhood diagnostic. Candidate areas at 0.05/0.10/0.15/0.20 were 16,800/4,000/400/0 m². Relative orbit and direction were unavailable in the returned metadata.

## Forecast feasibility

Historical SAR change and spatial support do not establish predictive skill. Forecasting remains NOT_IMPLEMENTED. A future forecast needs a defined outcome and lead time, calibrated predictors, independent event labels, temporally separated validation and uncertainty assessment. No causal or operational forecast is produced.

## Reproduction and integration

Use Python 3.12 with `processor/requirements-dev.txt` and set `PYTHONPATH=processor`. The scripts in `experiments/geospatial-enhancement/` accept local input paths and write only to ignored output directories. Run `evaluate.py --help`, `compare_baselines.py --help` and `verify_artifacts.py --help` for arguments. The optional `--development-live` requires Earth Search and COG access. The baseline comparison requires the baseline commit in Git.

The existing API fields remain available. Consumers may use the additional Water scene-selection, Flood spatial-support, Heat diagnostics, Atmosphere comparison-support and Development coherence fields. Atmosphere aggregate differences are null when support is insufficient. No frontend or shared entrypoint changes are required. Deploy the updated domain processor code with existing pinned dependencies. Preserve local-only source data and existing licensing restrictions.
