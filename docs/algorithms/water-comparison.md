# Historical water extent comparison

The PoC compares the existing Sentinel-2-derived categorical masks for `S2C_43QBB_20250312_0_L2A` (2025-03-12) and `S2C_43QBB_20250322_0_L2A` (2025-03-22), using their common valid pixels and NDWI threshold 0.0. Dates are ordered chronologically. Grid mismatch is handled with nearest-neighbour categorical resampling; unknown value 255 is preserved. In this observed run both grids already matched: 319×281, EPSG:32643, 10 m pixels.

Labels: 0 stable non-water, 1 stable water, 2 expansion (non-water to water), 3 depletion (water to non-water), 255 unknown if either observation is invalid. Areas use the affine pixel area of 100 m². The conservation identity is `later - earlier = expansion - depletion`.

Observed common valid coverage was 89,017 pixels (99.3061%). Earlier/later water area on that common footprint was 773,400/717,600 m². Stable water was 510,900 m²; expansion 206,700 m²; depletion 262,500 m²; net change -55,800 m² (-7.2149%). Identity passed.

This is exploratory threshold-based change, not independently accuracy-validated. No validated lake boundary was applied, so changes are not lake-specific. Invalid/cloud-obscured pixels are excluded rather than treated as depletion. Two observations alone do not establish drought, flooding, or causation.
