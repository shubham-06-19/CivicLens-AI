# Atmosphere processor integration

The package implements a bounded S5P-PAL AER_OT operation with NetCDF-4 parsing, wavelength selection, quality checks, projected regional aggregation, same-grid comparison, and artifact generation.

The regional finding geometry is the WGS84 union of generated relative-hotspot cell features; it is absent when no cells qualify. Per-cell values and the exploratory threshold remain in the GeoJSON artifact.

It intentionally does not edit the shared processor registry or requirements. The integration owner must:

- Add a Python 3.12-compatible netCDF4 dependency to processor/requirements.txt and test the wheel in the Python 3.12.9 image.
- Call register_atmosphere_processors(registry, store) from processor/app/main.py after creating the shared objects.
- Ensure processor result handling persists the Atmosphere finding and evidence instead of the current foundation diagnostic finding.

Unit tests are in processor/tests/unit/test_atmosphere.py. The real product run and locally pinned Python 3.9 experiment dependencies are under experiments/atmosphere. The production container dependency and registration have not been validated here.
