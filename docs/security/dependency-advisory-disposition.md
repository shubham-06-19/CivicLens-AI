# Advisory review — CL-D05-027B

Compared the twelve previously matched packages using [OSV version queries](https://api.osv.dev/v1/querybatch) and their returned affected ranges. The initial 211 IDs consolidate to 141 using the first CVE alias where present. After the prior Pillow fix 121 IDs remained. This targeted rescan covers the twelve packages only. Counts are matches, not proven exploits. Fixed examples span different release lines and may address only some advisories. Keep every nonzero row open.

| Package | Original → candidate | IDs before → after | After grouping | Examples of fixed versions from OSV | Scope and decision |
| --- | --- | --- | --- | --- | --- |
| [ch.qos.logback:logback-core](https://osv.dev/vulnerability/GHSA-25qh-j22f-pwp8) | 1.5.18 → 1.5.34 | 4 → 0 | 0 | 1.3.16, 1.5.19, 1.5.25, 1.5.33, 1.5.34 | Transitive runtime. Logging configuration and deserialization. Patched within 1.5, Maven passed. |
| [org.apache.logging.log4j:log4j-api](https://osv.dev/vulnerability/GHSA-qv9r-c865-cp47) | 2.24.3 → 2.25.5 | 1 → 0 | 0 | 2.25.5, 2.26.1 | Transitive runtime. Nonfinite encoding. Patched within 2.25 API line, Maven passed. |
| [com.fasterxml.jackson.core:jackson-databind](https://osv.dev/vulnerability/GHSA-3pjw-73gf-8qr5) | 2.19.1 → 2.19.1 | 12 → 12 | 12 | 2.18.10, 2.18.11, 2.18.8, 2.18.9, 2.21.4, 2.21.5, 2.21.6, 2.21.7, 2.22.1, 2.22.2, 2.22.3, 3.1.4 | Transitive runtime. JSON binding of public input. Evaluate coordinated Jackson BOM 2.21.7 with Spring. |
| [com.nimbusds:nimbus-jose-jwt](https://osv.dev/vulnerability/GHSA-xwmg-2g98-w7v9) | 9.37.3 → 9.37.4 | 1 → 0 | 0 | 10.0.2, 9.37.4 | Transitive runtime. Nested JWT parsing. Patched within 9.37, Maven passed. |
| [com.fasterxml.jackson.core:jackson-core](https://osv.dev/vulnerability/GHSA-72hv-8253-57qq) | 2.19.1 → 2.19.1 | 4 → 4 | 4 | 2.18.11, 2.18.6, 2.18.8, 2.21.1, 2.21.4, 2.21.7, 2.22.3 | Transitive runtime. Parser resource consumption. Test with databind before release. |
| [pillow](https://osv.dev/vulnerability/GHSA-22hg-r758-rrw9) | 11.1.0 → 13.0.0 | 90 → 0 | 0 | 12.1.1, 12.2.0, 12.3.0, 13.0.0 | Direct runtime. Untrusted image decoding. PyPI and running 13.0.0 verified. Processor suite passed. |
| [pip](https://osv.dev/vulnerability/GHSA-4xh5-x5gv-qwph) | 25.0.1 → 25.0.1 | 12 → 12 | 6 | 25.3, 26.0, 26.1, 26.1.2, 26.2, 26.2.0 | Direct build tool retained in runtime. Keep untrusted package sources disabled and update build image. |
| [pytest](https://osv.dev/vulnerability/GHSA-6w46-j5rx-g56g) | 8.3.5 → 8.3.5 | 2 → 2 | 1 | 9.0.3 | Direct test tool present in runtime. Remove from release stage or validate major update. |
| [setuptools](https://osv.dev/vulnerability/GHSA-5rjg-fvgr-3xxf) | 78.1.0 → 78.1.0 | 5 → 5 | 3 | 78.1.1, 83.0.0, 84.1.0 | Transitive build tooling. Restrict package builds and remove from final image. |
| [starlette](https://osv.dev/vulnerability/GHSA-2c2j-9gv5-cj73) | 0.46.2 → 0.46.2 | 14 → 14 | 7 | 0.47.2, 0.49.1, 1.0.1, 1.1.0, 1.3.0, 1.3.1 | Transitive runtime. Internal HTTP service. FastAPI pin constrains upgrades. Validate paired update and body limits. |
| [torch](https://osv.dev/vulnerability/GHSA-3749-ghw9-m3mg) | 2.6.0+cpu → 2.6.0+cpu | 22 → 22 | 19 | 2.10.0, 2.13.0, 2.7.0, 2.7.1, 2.7.1-rc1, 2.8.0, 2.9.0, 2.9.1 | Direct optional visual runtime. Pinned local weights only. Review deserialization and CPU operator exposure before changing CPU wheels. |
| [transformers](https://osv.dev/vulnerability/GHSA-29pf-2h5f-8g72) | 4.46.3 → 4.46.3 | 44 → 44 | 26 | 4.48.0, 4.49.0, 4.50.0, 4.51.0, 4.52.1, 4.53.0, 5.0.0, 5.0.0rc3, 5.10.0, 5.3.0, 5.5.0 | Direct optional visual runtime. Restrict to pinned offline checkpoints. Validate adapter before major upgrade. |

The final query returned 115 IDs. See [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/). No Pillow matches remained. The five previous critical matches were in that package. Full container and transitive coverage remain outstanding. No framework, numerical or model library upgrades were attempted. The NetCDF parser passed its fixture despite a NumPy binary-size warning. Recheck representative files with a compatible wheel build before release. Disabling the pytest cache in the read-only test container removed cache permission warnings without changing runtime permissions.

## 027C follow-up

[Release inventory and individual visual CVEs](runtime-dependency-inventory.md) supersede the candidate decisions above. The expanded inventory includes previously unmapped Maven dependencies.
