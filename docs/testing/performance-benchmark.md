# Local performance observations · CL-D05-028

17 December 2026, baseline fa4ea6a. Apple M1 Pro arm64, 10 CPUs, 16 GiB physical RAM, 36 GiB free disk. The initial host snapshot had 17,005 free and 168,616 inactive 16 KiB pages. Docker 29.4.2 reported 10 CPUs and 8,321,712,128 bytes. The running stack used Temurin 25.0.5.1, Python 3.12.9, PostgreSQL 17.5 with PostGIS 3.5 under amd64 emulation, Keycloak 26.3.3 and nginx 1.27 Alpine. Node 24.24.0 built the frontend. Host Node 25.8.1 drove Chrome. Processor release image, private Qwen CPU overlay, no visual overlay. Initial job inventory contained 36 successes and 11 historical failures, with no active jobs.

## Measurements

Sequential loopback requests using the existing Python API client after analyst PKCE login. Time includes response transfer, excluding JSON decoding, checksum work and sign-in. Median and nearest-rank P95 in milliseconds. Small samples make P95 the observed maximum except on the pooled browser rows. Single observations are listed separately.

| Measurement | n | Median | P95 |
| --- | ---: | ---: | ---: |
| Saved area list | 10 | 6.30 | 8.59 |
| Dashboard findings, largest inspected page of 20 | 10 | 7.02 | 11.17 |
| Water finding | 10 | 9.02 | 10.78 |
| Evidence metadata | 10 | 6.97 | 13.06 |
| Authorized artifact, 1,222,191 bytes | 10 | 13.49 | 34.26 |
| Cached job submission, Heat and Flood pooled | 2 | 12.94 | 13.81 |
| Summarize water, complete API query | 3 | 1114.12 | 7531.38 |
| Server-reported model ordering | 3 | 1094 | 7489 |
| Report endpoint including response transfer | 3 | 8.10 | 12.74 |
| Authenticated document load event | 33 | 130.60 | 180.60 |
| Navigation to observed heading and signed-in controls | 33 | 538.17 | 655.77 |

One isolated base Compose launch from tracked files reached healthy status in 39.848 s with cached images, fresh volumes and alternate loopback ports. No image build or pull included. One Heat run took 0.54 s and one Flood run took 7.22 s from submission through observed success, with 0.5 s polling. Qwen ordering times were 7489, 1084 and 1094 ms. Report formatting and transfer were measured together.

## Sampled resource use

Ten Docker stats snapshots during the API, analysis and Qwen sequence. Values are median / observed maximum. Combined values sum each snapshot before aggregation. Docker CPU percentages can exceed 100 across cores. Samples are neither continuous peaks nor a host memory guarantee.

| Service | CPU % | Memory MiB |
| --- | ---: | ---: |
| Backend | 3.03 / 40.56 | 323.90 / 326.10 |
| Processor | 8.42 / 100.61 | 422.70 / 422.70 |
| Frontend | 0.08 / 1.76 | 15.77 / 16.24 |
| Database | 1.31 / 31.16 | 140.45 / 154.10 |
| Keycloak | 2.23 / 50.11 | 611.50 / 612.00 |
| Qwen | 0.01 / 1025.81 | 1300.48 / 1301.50 |
| Combined | 141.97 / 1059.05 | 2814.85 / 2818.47 |

## Browser

Headless Chrome 149 on localhost. One initial signed-out load event took 187.9 ms. Eleven direct navigations each at widths 1440, 768 and 390 used an authenticated profile. Median observed readiness was 552.78, 538.17 and 535.67 ms respectively. Readiness includes polling at 200 ms intervals and excludes later data and map completion. A cited answer appeared in 1.63 s once. The downloaded 5,319-byte report matched its preview.

The production JS entry was 303.21 kB (93.71 gzip), MapLibre 1,054.18 kB (285.06 gzip). The dashboard lazy-loads CivicMap. Chrome observed the map chunk on nine desktop routes, including Nutrition and Development where the canvas was initially absent. Seven desktop routes showed a map canvas. Education and Intelligence avoided the map chunk. Canvas presence does not establish frame rate or street map availability. The dashboard presents six recent observations. No larger-than-available or multi-user load was simulated. The bundle warning is a follow-up optimization.

A separate authenticated Roads check observed a loaded photograph and annotation control 205 ms after selecting a saved analysis (n=1, 200 ms polling, concurrent regression work). No review was submitted in that browser check.
