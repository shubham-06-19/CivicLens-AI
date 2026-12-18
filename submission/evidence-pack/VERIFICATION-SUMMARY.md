# Verification summary

## Feature freeze

[CL-D05-028](../../evidence/CL-D05-028.md) records 81 backend, 123 processor and 77 frontend tests. The total was 281 passed, zero failed and zero skipped. Twelve migrations ran through V180. The browser recorded 33 authenticated route and viewport checks and 60 original artifact integrity checks. These are separate checks, not extra unit tests.

## Release and independent installation

[CL-D06-029A](../../evidence/CL-D06-029A.md) records 12 focused demo-loader tests and six additional setup tests. The later run reported 18 focused tests including the original 12. Do not sum them as 30 unique tests.

[CL-D06-029B](../../evidence/CL-D06-029B.md) records four fresh demonstration jobs, 14 verified artifact retrieval paths and unchanged record counts on replay. The source archive was built from b4e7815f7ae818f111a99a8538ec5d6c69905036. Setup and source build/start took 106.51 seconds. First load took 20.64 seconds, repeat 1.90 seconds and diagnostic 6.05 seconds. The same host and cached build layers were used. This is not a clean physical-machine or fully uncached build test.

## Performance

The [benchmark](../../docs/testing/performance-benchmark.md) reports 2.75 GiB combined peak sampled memory across ten snapshots with private Qwen and no visual overlay. It is not a continuous peak or capacity guarantee. Latencies and sample sizes are in the benchmark. No large concurrent load test was established.

## Scientific verification

[Geospatial reliability](../../evidence/CL-D04-022.md) recorded 87 processor tests and 57 artifact checks. These overlap other suites and are not added to 281. The [integrated enhancement](../../evidence/CL-D04-023.md) records coverage, uncertainty and abstention. Independent Flood accuracy and visual domain classification remain unvalidated.
