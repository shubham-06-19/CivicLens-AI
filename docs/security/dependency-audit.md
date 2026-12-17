# Dependency audit

The frontend npm audit returned zero reported vulnerabilities. OSV querybatch
checked 93 distinct Maven and PyPI package versions from the packaged backend
JAR and running processor inventory. Twelve packages matched 211 advisory IDs.
The advisory database labeled 5 critical, 55 high, 50 moderate, 10 low and 91
unspecified. These counts are advisory IDs and include optional and development
packages. They do not establish exploitability.

All five critical matches were Pillow decoder advisories. The processor pin
was moved from 11.1.0 to 13.0.0, the fixed version identified by OSV and
available on public PyPI. The original inventory predates that change.

The rebuilt processor passed 96 tests with Pillow 13.0.0. A repeat OSV scan
matched six Python packages and excluded Pillow. Other matched packages include Jackson, Logback, Nimbus JOSE, Log4j API,
Starlette, Torch, Transformers, pytest, pip and setuptools. Review affected
ranges and deployment reachability before release. Torch and Transformers
are present in the visual runtime. Pytest is used for verification. Maven
dependency:list failed to resolve plugin dependencies, so the packaged JAR
inventory was used. Container tags are mutable and image scanning remains
outstanding. Model manifests pin local weights and licenses. Dataset terms
and attribution must be checked before redistribution.

See the [027B disposition](dependency-advisory-disposition.md) for the targeted rescan and candidate Java versions.
