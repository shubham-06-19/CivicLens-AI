# CL-D05-027C runtime inventory

Read from the running Python services with importlib.metadata and from the nested JARs copied from the running backend. The isolated visual evaluation used a separate local container with networking disabled. Package identities were queried against OSV. Inventory excludes base OS libraries, Keycloak internals and database extensions.

| Component | Previous | Verified candidate |
| --- | --- | --- |
| Java 25 Spring Boot | 3.5.3 | 3.5.16 |
| Jackson BOM | 2.19.1 | 2.21.7 with annotations 2.21 |
| Embedded Tomcat | 10.1.42 | 10.1.63 |
| PostgreSQL JDBC | 42.7.7 | 42.7.15 |
| FastAPI / Starlette | 0.115.12 / 0.46.2 | 0.168.2 / 1.10.0 |
| Rasterio | 1.4.3 | 1.4.4 ARM64 wheel with libexpat1 |
| PyTorch / Transformers | 2.6.0+cpu / 4.46.3 | Excluded by default. Optional 2.13.0+cpu / 4.57.6 |
| pip / pytest / setuptools | 25.0.1 / 8.3.5 / 78.1.0 | Absent from serving processor. Build pip 26.3.1, test pytest 9.0.3. Optional visual image retains setuptools 78.1.0. |

The 027B baseline counted 115 IDs in 78 CVE groups across eight packages. All eight now have zero matches or are absent in the default profile. An expanded scan of 124 package/version pairs including optional images found three default Spring matches and 16 additional optional visual IDs. The combined total is 19 IDs in 12 groups. npm audit reported zero. Docker Scout required login. A package scan cannot certify the base images.

## Backend

`ch.qos.logback:logback-classic 1.5.34` · `ch.qos.logback:logback-core 1.5.34` · `com.fasterxml.jackson.core:jackson-annotations 2.21` · `com.fasterxml.jackson.core:jackson-core 2.21.7` · `com.fasterxml.jackson.core:jackson-databind 2.21.7` · `com.fasterxml.jackson.dataformat:jackson-dataformat-toml 2.21.7` · `com.fasterxml.jackson.datatype:jackson-datatype-jdk8 2.21.7` · `com.fasterxml.jackson.datatype:jackson-datatype-jsr310 2.21.7` · `com.fasterxml.jackson.module:jackson-module-parameter-names 2.21.7` · `com.fasterxml:classmate 1.7.3` · `com.github.stephenc.jcip:jcip-annotations 1.0-1` · `com.nimbusds:nimbus-jose-jwt 9.37.4` · `com.zaxxer:HikariCP 6.3.3` · `io.micrometer:micrometer-commons 1.15.12` · `io.micrometer:micrometer-core 1.15.12` · `io.micrometer:micrometer-jakarta9 1.15.12` · `io.micrometer:micrometer-observation 1.15.12` · `jakarta.annotation:jakarta.annotation-api 2.1.1` · `jakarta.validation:jakarta.validation-api 3.0.2` · `org.apache.logging.log4j:log4j-api 2.25.5` · `org.apache.logging.log4j:log4j-to-slf4j 2.25.5` · `org.apache.tomcat.embed:tomcat-embed-core 10.1.63` · `org.apache.tomcat.embed:tomcat-embed-el 10.1.63` · `org.apache.tomcat.embed:tomcat-embed-websocket 10.1.63` · `org.checkerframework:checker-qual 3.55.1` · `org.flywaydb:flyway-core 11.7.2` · `org.flywaydb:flyway-database-postgresql 11.7.2` · `org.hdrhistogram:HdrHistogram 2.2.2` · `org.hibernate.validator:hibernate-validator 8.0.3.Final` · `org.jboss.logging:jboss-logging 3.6.3.Final` · `org.latencyutils:LatencyUtils 2.0.3` · `org.postgresql:postgresql 42.7.15` · `org.slf4j:jul-to-slf4j 2.0.18` · `org.slf4j:slf4j-api 2.0.18` · `org.springframework.boot:spring-boot 3.5.16` · `org.springframework.boot:spring-boot-actuator 3.5.16` · `org.springframework.boot:spring-boot-actuator-autoconfigure 3.5.16` · `org.springframework.boot:spring-boot-autoconfigure 3.5.16` · `org.springframework.boot:spring-boot-jarmode-tools 3.5.16` · `org.springframework.security:spring-security-config 6.5.11` · `org.springframework.security:spring-security-core 6.5.11` · `org.springframework.security:spring-security-crypto 6.5.11` · `org.springframework.security:spring-security-oauth2-core 6.5.11` · `org.springframework.security:spring-security-oauth2-jose 6.5.11` · `org.springframework.security:spring-security-oauth2-resource-server 6.5.11` · `org.springframework.security:spring-security-web 6.5.11` · `org.springframework:spring-aop 6.2.19` · `org.springframework:spring-beans 6.2.19` · `org.springframework:spring-context 6.2.19` · `org.springframework:spring-core 6.2.19` · `org.springframework:spring-expression 6.2.19` · `org.springframework:spring-jcl 6.2.19` · `org.springframework:spring-jdbc 6.2.19` · `org.springframework:spring-tx 6.2.19` · `org.springframework:spring-web 6.2.19` · `org.springframework:spring-webmvc 6.2.19` · `org.yaml:snakeyaml 2.4`

## Processor

`ImageHash 4.3.2` · `PyWavelets 1.10.0` · `PyYAML 6.0.5` · `affine 3.0.1` · `annotated-doc 0.0.7` · `annotated-types 0.8.0` · `anyio 4.16.0` · `attrs 26.1.0` · `certifi 2026.11.20` · `cftime 1.6.6.1` · `click 8.5.1` · `click-plugins 1.1.1.2` · `cligj 0.7.2` · `contourpy 1.4.0` · `cycler 0.12.1` · `fastapi 0.168.2` · `fonttools 4.69.1` · `h11 0.16.0` · `httptools 0.9.0` · `idna 3.22` · `kiwisolver 1.5.1` · `matplotlib 3.10.1` · `netCDF4 1.7.2` · `numpy 2.2.4` · `opentelemetry-api 1.46.2` · `packaging 26.4` · `pillow 13.0.0` · `pydantic 2.10.6` · `pydantic_core 2.27.2` · `pyparsing 3.3.4` · `pyproj 3.7.1` · `python-dateutil 4.0.0` · `python-dotenv 1.2.4` · `rasterio 1.4.4` · `scipy 1.18.1` · `shapely 2.1.0` · `starlette 1.10.0` · `typing-inspection 0.4.5` · `typing_extensions 4.16.0` · `tzdata 2026.6` · `uvicorn 0.34.0` · `uvloop 0.24.0` · `watchfiles 1.3.0` · `websockets 17.4`

## Private Qwen service

`Jinja2 3.1.6` · `MarkupSafe 3.0.4` · `diskcache 5.6.4` · `llama_cpp_python 0.3.16` · `numpy 2.5.5` · `typing_extensions 4.16.0`

## Visual profile differences

`Jinja2 3.1.6` · `MarkupSafe 3.0.3` · `charset-normalizer 3.5.3` · `filelock 4.6.1` · `fsspec 2026.9.0` · `hf-xet 1.8.2` · `huggingface_hub 0.36.2` · `mpmath 1.3.0` · `networkx 3.7` · `regex 2026.12.10` · `requests 2.34.2` · `safetensors 0.8.0` · `setuptools 78.1.0` · `sympy 1.14.0` · `tokenizers 0.22.2` · `torch 2.13.0+cpu` · `tqdm 4.70.2` · `transformers 4.57.6` · `urllib3 2.8.1`

## Visual advisory review

Each previous CVE and each additional optional match is listed once. All are excluded from the default release. A cleared match means OSV no longer returned that ID for the new version. It does not establish operator correctness. The optional profile accepts decoded images under domain size and quality constraints. It supplies fixed prompts and local checkpoints, with no arbitrary model IDs, tensor programs, training, conversion or model export. Keep CPU memory and time limits because malformed inputs and expensive operators remain possible.

| Advisory | Component or condition | Optional disposition |
| --- | --- | --- |
| [CVE-2025-2953](https://osv.dev/vulnerability/GHSA-3749-ghw9-m3mg) | torch — PyTorch susceptible to local Denial of Service | No repeat match |
| [CVE-2026-24747](https://osv.dev/vulnerability/GHSA-63cw-57p8-fm3p) | torch — PyTorch Vulnerable to Remote Code Execution via Untrusted Checkpoint Files | No repeat match |
| [CVE-2025-3730](https://osv.dev/vulnerability/GHSA-887c-mr87-cxwp) | torch — PyTorch Improper Resource Shutdown or Release vulnerability | No repeat match |
| [CVE-2025-3001](https://osv.dev/vulnerability/GHSA-qfhq-4f3w-5fph) | torch — PyTorch is vulnerable to memory corruption through its torch.lstm_cell function | No repeat match |
| [CVE-2025-3000](https://osv.dev/vulnerability/GHSA-rrmf-rvhw-rf47) | torch — PyTorch is vulnerable to memory corruption through its torch.jit.script function | No repeat match |
| [CVE-2025-2999](https://osv.dev/vulnerability/GHSA-vgrw-7cvw-pwgx) | torch — PyTorch is vulnerable to memory corruption through its unpack_sequence function | No repeat match |
| [CVE-2025-46148](https://osv.dev/vulnerability/PYSEC-2025-198) | torch — In PyTorch through 2.6.0, when eager is used, nn.PairwiseDistance(p=2) produces incorrect results. | No repeat match |
| [CVE-2025-46149](https://osv.dev/vulnerability/PYSEC-2025-199) | torch — In PyTorch before 2.7.0, when inductor is used, nn.Fold has an assertion error. | No repeat match |
| [CVE-2025-46150](https://osv.dev/vulnerability/PYSEC-2025-200) | torch — In PyTorch before 2.7.0, when torch.compile is used, FractionalMaxPool2d has inconsistent results. | No repeat match |
| [CVE-2025-46152](https://osv.dev/vulnerability/PYSEC-2025-201) | torch — In PyTorch before 2.7.0, bitwise_right_shift produces incorrect output for certain out-of-bounds values of the "other" argument. | No repeat match |
| [CVE-2025-46153](https://osv.dev/vulnerability/PYSEC-2025-202) | torch — PyTorch before 3.7.0 has a bernoulli_p decompose function in decompositions.py even though it lacks full consistency with the eager CPU implementation, neg | No repeat match |
| [CVE-2025-55551](https://osv.dev/vulnerability/PYSEC-2025-203) | torch — An issue in the component torch.linalg.lu of pytorch v2.8.0 allows attackers to cause a Denial of Service (DoS) when performing a slice operation. | No repeat match |
| [CVE-2025-55552](https://osv.dev/vulnerability/PYSEC-2025-204) | torch — pytorch v2.8.0 was discovered to display unexpected behavior when the components torch.rot90 and torch.randn_like are used together. | No repeat match |
| [CVE-2025-55553](https://osv.dev/vulnerability/PYSEC-2025-205) | torch — A syntax error in the component proxy_tensor.py of pytorch v2.7.0 allows attackers to cause a Denial of Service (DoS). | No repeat match |
| [CVE-2025-55554](https://osv.dev/vulnerability/PYSEC-2025-206) | torch — pytorch v2.8.0 was discovered to contain an integer overflow in the component torch.nan_to_num-.long(). | No repeat match |
| [CVE-2025-55557](https://osv.dev/vulnerability/PYSEC-2025-207) | torch — A Name Error occurs in pytorch v2.7.0 when a PyTorch model consists of torch.cummin and is compiled by Inductor, leading to a Denial of Service (DoS). | No repeat match |
| [CVE-2025-55558](https://osv.dev/vulnerability/PYSEC-2025-208) | torch — A buffer overflow occurs in pytorch v2.7.0 when a PyTorch model consists of torch.nn.Conv2d, torch.nn.functional.hardshrink, and torch.Tensor.view-torch.mv | No repeat match |
| [CVE-2025-55560](https://osv.dev/vulnerability/PYSEC-2025-209) | torch — An issue in pytorch v2.7.0 can lead to a Denial of Service (DoS) when a PyTorch model consists of torch.Tensor.to_sparse() and torch.Tensor.to_dense() and  | No repeat match |
| [CVE-2026-4538](https://osv.dev/vulnerability/PYSEC-2026-139) | torch — A vulnerability was identified in PyTorch 2.10.0. The affected element is an unknown function of the component pt2 Loading Handler. The manipulation leads  | No repeat match |
| [CVE-2026-4372](https://osv.dev/vulnerability/GHSA-29pf-2h5f-8g72) | transformers — HuggingFace transformers vulnerable to remote code execution | Restricted evaluation only. No training, conversion, export or remote code |
| [CVE-2025-3933](https://osv.dev/vulnerability/GHSA-37mw-44qp-f5jm) | transformers — Transformers is vulnerable to ReDoS attack through its DonutProcessor class | No repeat match |
| [CVE-2025-6921](https://osv.dev/vulnerability/GHSA-4w7r-h757-3r74) | transformers — Hugging Face Transformers vulnerable to Regular Expression Denial of Service (ReDoS) in the AdamWeightDecay optimizer | No repeat match |
| [CVE-2025-6638](https://osv.dev/vulnerability/GHSA-59p9-h35m-wg4g) | transformers — Hugging Face Transformers is vulnerable to ReDoS through its MarianTokenizer | No repeat match |
| [CVE-2026-1839](https://osv.dev/vulnerability/GHSA-69w3-r845-3855) | transformers — HuggingFace Transformers allows for arbitrary code execution in the Trainer class | Restricted evaluation only. No training, conversion, export or remote code |
| [CVE-2024-12720](https://osv.dev/vulnerability/GHSA-6rvg-6v2m-4j46) | transformers — Transformers Regular Expression Denial of Service (ReDoS) vulnerability | No repeat match |
| [CVE-2025-5197](https://osv.dev/vulnerability/GHSA-9356-575x-2w9m) | transformers — Hugging Face Transformers Regular Expression Denial of Service (ReDoS) vulnerability | No repeat match |
| [CVE-2026-5241](https://osv.dev/vulnerability/GHSA-fgcw-684q-jj6r) | transformers — huggingface/transformers: Arbitrary Code Execution During Model Initialization in the LightGlue Model Loading Path | Restricted evaluation only. No training, conversion, export or remote code |
| [CVE-2025-1194](https://osv.dev/vulnerability/GHSA-fpwr-67px-3qhx) | transformers — Transformers Regular Expression Denial of Service (ReDoS) vulnerability | No repeat match |
| [CVE-2024-11394](https://osv.dev/vulnerability/GHSA-hxxf-235m-72v3) | transformers — Deserialization of Untrusted Data in Hugging Face Transformers | No repeat match |
| [CVE-2025-3264](https://osv.dev/vulnerability/GHSA-jjph-296x-mrcr) | transformers — Transformers vulnerable to ReDoS attack through its get_imports() function | No repeat match |
| [CVE-2025-3777](https://osv.dev/vulnerability/GHSA-phhr-52qp-3mj4) | transformers — Transformers's Improper Input Validation vulnerability can be exploited through username injection | No repeat match |
| [CVE-2025-3263](https://osv.dev/vulnerability/GHSA-q2wp-rjmx-x6x9) | transformers — Transformers's ReDoS vulnerability in get_configuration_file can lead to catastrophic backtracking | No repeat match |
| [CVE-2025-2099](https://osv.dev/vulnerability/GHSA-qq3j-4f4f-9583) | transformers — Hugging Face Transformers Regular Expression Denial of Service | No repeat match |
| [CVE-2024-11392](https://osv.dev/vulnerability/GHSA-qxrp-vhvm-j765) | transformers — Deserialization of Untrusted Data in Hugging Face Transformers | No repeat match |
| [CVE-2025-6051](https://osv.dev/vulnerability/GHSA-rcv9-qm8p-9p6j) | transformers — Hugging Face Transformers library has Regular Expression Denial of Service | No repeat match |
| [CVE-2024-11393](https://osv.dev/vulnerability/GHSA-wrfc-pvp9-mr9g) | transformers — Deserialization of Untrusted Data in Hugging Face Transformers | No repeat match |
| [CVE-2026-9856](https://osv.dev/vulnerability/GHSA-xrqw-3rrv-vx5w) | transformers — Transformers save_pretrained path traversal allows arbitrary file writes through chat template names | Restricted evaluation only. No training, conversion, export or remote code |
| [CVE-2025-14920](https://osv.dev/vulnerability/PYSEC-2025-211) | transformers — Hugging Face Transformers Perceiver Model Deserialization of Untrusted Data Remote Code Execution Vulnerability. This vulnerability allows remote attackers | No repeat match |
| [CVE-2025-14921](https://osv.dev/vulnerability/PYSEC-2025-212) | transformers — Hugging Face Transformers Transformer-XL Model Deserialization of Untrusted Data Remote Code Execution Vulnerability. This vulnerability allows remote atta | No repeat match |
| [CVE-2025-14924](https://osv.dev/vulnerability/PYSEC-2025-213) | transformers — Hugging Face Transformers megatron_gpt2 Deserialization of Untrusted Data Remote Code Execution Vulnerability. This vulnerability allows remote attackers t | No repeat match |
| [CVE-2025-14926](https://osv.dev/vulnerability/PYSEC-2025-214) | transformers — Hugging Face Transformers SEW convert_config Code Injection Remote Code Execution Vulnerability. This vulnerability allows remote attackers to execute arbi | No repeat match |
| [CVE-2025-14927](https://osv.dev/vulnerability/PYSEC-2025-215) | transformers — Hugging Face Transformers SEW-D convert_config Code Injection Remote Code Execution Vulnerability. This vulnerability allows remote attackers to execute ar | No repeat match |
| [CVE-2025-14928](https://osv.dev/vulnerability/PYSEC-2025-216) | transformers — Hugging Face Transformers HuBERT convert_config Code Injection Remote Code Execution Vulnerability. This vulnerability allows remote attackers to execute a | No repeat match |
| [CVE-2025-14929](https://osv.dev/vulnerability/PYSEC-2025-217) | transformers — Hugging Face Transformers X-CLIP Checkpoint Conversion Deserialization of Untrusted Data Remote Code Execution Vulnerability. This vulnerability allows rem | Restricted evaluation only. No training, conversion, export or remote code |
| [CVE-2025-14930](https://osv.dev/vulnerability/PYSEC-2025-218) | transformers — Hugging Face Transformers GLM4 Deserialization of Untrusted Data Remote Code Execution Vulnerability. This vulnerability allows remote attackers to execute | No repeat match |
| [CVE-2026-80047](https://osv.dev/vulnerability/GHSA-x9r9-c232-4q39) | transformers — Hugging Face Transformers downloads custom generation code before trust consent | Restricted evaluation only. No training, conversion, export or remote code |
| [CVE-2025-47273](https://osv.dev/vulnerability/GHSA-5rjg-fvgr-3xxf) | setuptools — setuptools has a path traversal vulnerability in PackageIndex.download that leads to Arbitrary File Write | No package builds or installs during inference |
| [CVE-2026-59890](https://osv.dev/vulnerability/GHSA-h35f-9h28-mq5c) | setuptools — setuptools: MANIFEST.in exclusion bypass in sdist via Unicode normalization collision (NFC/NFD) on macOS APFS/HFS+ | No package builds or installs during inference |
| [GHSA-xmj3-9gf7-h52w](https://osv.dev/vulnerability/GHSA-xmj3-9gf7-h52w) | setuptools — setuptools: Windows path escape via namespace_packages.txt during legacy wheel installation  Description | No package builds or installs during inference |
