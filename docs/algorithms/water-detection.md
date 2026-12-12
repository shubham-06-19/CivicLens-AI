# Water detection algorithm (exploratory)

Input is the aligned real Sentinel-2 L2A Green (B03), NIR (B08) and SCL raster for scene `S2C_43QBB_20250312_0_L2A` (2025-03-12), EPSG:32643, 10 m output grid. Integer reflectance is converted exactly once using the source metadata scale 0.0001 and offset -0.1 before NDWI. SCL valid classes are 2, 4, 5, 6; classes 0, 1, 3, 7, 8, 9, 10, 11 are excluded as no-data/saturated, cloud shadow, unclassified/cloud probability, cirrus, and snow. Raster NoData masks, nonfinite values and zero denominator also become unknown.

`NDWI=(Green-NIR)/(Green+NIR)`. The initial threshold is 0.0 and is exploratory, not a universal or independently validated water classifier. Output mask values are 0 valid non-water, 1 valid water, and 255 unknown. No water area is extrapolated into unknown pixels. Pixel area comes from the affine determinant: 100 m².

Observed results: 89,037 valid and 602 unknown pixels (99.3284% valid). At threshold 0.0, 7,737 pixels are classified water: 773,700 m² (0.7737 km²), 8.6896% of valid pixels. Sensitivity areas for thresholds -0.1, 0.0, 0.1, 0.2, 0.3 are respectively 929,600; 773,700; 707,400; 653,500; 610,600 m². This AOI contains non-lake land; the detected area is not attributed exclusively to Powai Lake. No independent reference polygon/accuracy assessment was used.
