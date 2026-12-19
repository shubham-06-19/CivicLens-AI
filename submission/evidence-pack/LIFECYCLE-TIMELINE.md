# Lifecycle timeline



Workstreams overlap. Commits identify representative deliverables.



## 1. Problem discovery

**Objective**  Frame civic evidence needs

**Work**  Recorded intended users and problem

**Decision**  Government oversight is an intended use

**Deliverable**  Product baseline

**Validation**  Requirements consistency checks

**Evidence**  [CL-D01-002.md](../../evidence/CL-D01-002.md) · 8848a69e2e1763e748c8875f8bd4249f8f1754cf

**Limit**  No official adoption or independent stakeholder study established



## 2. Requirements engineering

**Objective**  Define measurable scope

**Work**  Catalogued 70 functional and 15 nonfunctional requirements

**Decision**  Stable IDs and acceptance methods

**Deliverable**  Requirements and traceability matrix

**Validation**  85 of 85 catalog coverage recorded

**Evidence**  [CL-D01-002.md](../../evidence/CL-D01-002.md) · 8848a69e2e1763e748c8875f8bd4249f8f1754cf

**Limit**  Initially proposed, implementation status varies



## 3. Repository initialization

**Objective**  Establish governed workspace

**Work**  Created Git layout, ignore rules and evidence conventions

**Decision**  Keep credentials and generated data outside Git

**Deliverable**  Repository hierarchy and AGENTS.md

**Validation**  Structure and whitespace checked

**Evidence**  [CL-D01-001-FIX.md](../../evidence/CL-D01-001-FIX.md) · f610cf9430089e1bfa590cb722dc4c88d8a66a2b

**Limit**  License pending owner decision



## 4. Environment assessment

**Objective**  Identify runtime blockers

**Work**  Inspected host tools and isolated Python environment

**Decision**  Use container runtime versions and preserve host software

**Deliverable**  Environment assessment and smoke checks

**Validation**  GeoTIFF float precision failure corrected and regression passed

**Evidence**  [CL-D01-003A.md](../../evidence/CL-D01-003A.md) · 81a4c03c64c71b54a5f8da0175d0125efe7e6b31

**Limit**  Docker initially inaccessible and Python 3.9 was a PoC environment



## 5. Satellite feasibility

**Objective**  Test real observations

**Work**  Queried Sentinel-2, acquired windows, compared water and tested SAR and thermal workflows

**Decision**  Replace inaccessible SAR source and incompatible geometry

**Deliverable**  Water, Flood and Heat PoCs and source manifests

**Validation**  21 historical tests and 50 satellite tests at Heat closure

**Evidence**  [CL-D01-003G.md](../../evidence/CL-D01-003G.md) · 28be8ecf8faf6734594e8ecc7fe5df027248c1c3

**Limit**  Flood exploratory with no independent accuracy validation and Heat measures surface temperature



## 6. Visual feasibility

**Objective**  Evaluate CPU visual tools

**Work**  Benchmarked DINOv2 on 20 attributed street images and duplicate variants

**Decision**  Defer domain classifiers without labels

**Deliverable**  Embedding adapter and benchmark

**Validation**  384-dimensional CPU embeddings and offline reload verified

**Evidence**  [CL-D01-004.md](../../evidence/CL-D01-004.md) · 058c7a6213318deb7d04779eae47946aa0faf205

**Limit**  No validated defect or food classification



## 7. Architecture and contracts

**Objective**  Define boundaries for parallel work

**Work**  Designed modular backend, private processor, spatial storage and API contracts

**Decision**  Postgres jobs, Flyway and explicit domain interfaces

**Deliverable**  HLD, detailed design and freeze

**Validation**  Contract review and ownership matrix

**Evidence**  [CL-D01-005C.md](../../evidence/CL-D01-005C.md) · 0aeda227970451ec906b0bc2d6c49f8dd41226cd

**Limit**  Java 21 and Gradle proposal later amended to Java 25 and Maven



## 8. Parallel foundation

**Objective**  Implement shared infrastructure

**Work**  Merged backend, processor and frontend tracks

**Decision**  Separate ownership and integration gate

**Deliverable**  Spring Boot, FastAPI and React foundation

**Validation**  Authenticated diagnostic with PostGIS and artifact persistence

**Evidence**  [CL-D01-006D.md](../../evidence/CL-D01-006D.md) · 9a70ad03bb504205e795f922e2e4a938b5cc9dcc

**Limit**  Diagnostic is not scientific analysis



## 9. Environmental domains

**Objective**  Integrate scientific workflows

**Work**  Implemented Water, Flood, Heat and Atmosphere vertical slices

**Decision**  Respect valid coverage and exploratory status

**Deliverable**  Four domain APIs and dashboards

**Validation**  Authenticated workflows after OIDC correction

**Evidence**  [CL-D02-011-R2.md](../../evidence/CL-D02-011-R2.md) · 7d0d1eb4c0ac8056aea27057b1673ffc5ee07743

**Limit**  Cached inputs and sparse atmospheric support limit claims



## 10. Community domains

**Objective**  Support human-assisted observation

**Work**  Integrated Nutrition, Roads, Sanitation, Education and Development

**Decision**  Require attribution, privacy approval and review

**Deliverable**  Domain workflows and persistence

**Validation**  Authenticated batch acceptance

**Evidence**  [CL-D03-019.md](../../evidence/CL-D03-019.md) · 8c69b4e6e396feb90a0507c10162705ec0829ecf

**Limit**  No validated automatic defects or food identification



## 11. AI intelligence

**Objective**  Ground answers in authorized findings

**Work**  Implemented scoped retrieval, citations and reports

**Decision**  Deterministic fallback and abstention

**Deliverable**  Intelligence service

**Validation**  Cross-domain authorization and citation checks

**Evidence**  [CL-D03-014.md](../../evidence/CL-D03-014.md) · a29cd092254709433d981b631a9007e0e3c81150

**Limit**  Initial live local model verification pending



## 12. Complete integration

**Objective**  Verify all domains together

**Work**  Registered final domain operations and checked artifacts

**Decision**  Preserve review and owner boundaries

**Deliverable**  Unified application

**Validation**  Ten-domain authenticated runtime acceptance

**Evidence**  [CL-D03-019.md](../../evidence/CL-D03-019.md) · 8c69b4e6e396feb90a0507c10162705ec0829ecf

**Limit**  Human-assisted evidence and exploratory findings



## 13. Visual and language enhancements

**Objective**  Evaluate optional inference

**Work**  Added OWL-ViT suggestions and Qwen claim ordering

**Decision**  Unconfirmed suggestions and bounded claim permutations

**Deliverable**  CPU adapters and validation

**Validation**  Real local Qwen and OWL abstention checks

**Evidence**  [CL-D04-023.md](../../evidence/CL-D04-023.md) · 79c8bb8f98cf61d976e329d4469f471e8659e124

**Limit**  Visual accuracy not evaluated and visual overlay excluded



## 14. Scientific reliability

**Objective**  Expose coverage and uncertainty

**Work**  Compared enhanced methods on real cached observations

**Decision**  Reject unsupported aggregate trends and retain diagnostics

**Deliverable**  Domain reliability fields and maps

**Validation**  87 processor tests and 57 artifact checks recorded

**Evidence**  [CL-D04-022.md](../../evidence/CL-D04-022.md) · 7bdb5ce02d97b4b85ef7ab1f7693b3592eecf535

**Limit**  No independent scientific accuracy validation



## 15. Nontechnical UX design

**Objective**  Make workflows accessible

**Work**  Audited routes and specified navigation, components and journeys

**Decision**  Map-first, progressive disclosure and plain language

**Deliverable**  Design system and acceptance criteria

**Validation**  Design review and source audit

**Evidence**  [CL-D04-024.md](../../evidence/CL-D04-024.md) · bb8413bf63a6f02998b7dc8561496076a7f62f6b

**Limit**  Design evidence alone does not establish usability



## 16. Parallel frontend

**Objective**  Implement shared shell and domain UX

**Work**  Merged shell, environmental, community and assistant tracks

**Decision**  Preserve API and review boundaries

**Deliverable**  Responsive domain workspaces

**Validation**  Authenticated runtime and responsive checks

**Evidence**  [CL-D04-026.md](../../evidence/CL-D04-026.md) · 14839d8e95129519553bcef998341c9b82a9e6e1

**Limit**  Formal assistive technology review remains open



## 17. Security remediation

**Objective**  Review local release risks

**Work**  Audited dependencies, provider controls and authorization; fixed defects

**Decision**  Restrict deployment and exclude visual overlay

**Deliverable**  Security disposition and tests

**Validation**  Bounded dependency and access checks

**Evidence**  [CL-D05-027B.md](../../evidence/CL-D05-027B.md) · a4681d14acbb3219a0367f9140c215846b5470f9

**Limit**  Residual advisories and incomplete OS coverage



## 18. Performance and reliability

**Objective**  Measure bounded local behavior

**Work**  Sampled resource use and tested recovery and browser routes

**Decision**  Keep inference serialized and local

**Deliverable**  Benchmark and recovery records

**Validation**  281 final tests and 33 browser checks

**Evidence**  [CL-D05-028.md](../../evidence/CL-D05-028.md) · d4cc4a3297881df72e27da12262d0aadc0da7a2c

**Limit**  Ten resource samples on one host and no load guarantee



## 19. Feature freeze

**Objective**  Set release baseline

**Work**  Recorded final tests, migrations and artifact checks

**Decision**  Freeze local authenticated profile

**Deliverable**  Acceptance report

**Validation**  281 passed, zero failures or skips

**Evidence**  [CL-D05-028.md](../../evidence/CL-D05-028.md) · d4cc4a3297881df72e27da12262d0aadc0da7a2c

**Limit**  Public hosting unsupported



## 20. Release packaging

**Objective**  Make evaluator workflow repeatable

**Work**  Built resumable real-photo loader, scripts and guides

**Decision**  Keep independent reviewer and separate optional model setup

**Deliverable**  Source archive and release documentation

**Validation**  18 focused tests and archive checksum verified

**Evidence**  [CL-D06-029A.md](../../evidence/CL-D06-029A.md) · 5f04dbc36da762c2b64bcd745c07b5d80e61bd17

**Limit**  License and credential rotation remain owner decisions



## 21. Independent installation

**Objective**  Verify extracted source

**Work**  Built fresh project with new credentials and volumes; ran browser and repeat checks

**Decision**  Preserve existing volumes and use unique ports

**Deliverable**  Independent acceptance record

**Validation**  Four successful demo jobs and 14 artifact paths verified

**Evidence**  [CL-D06-029B.md](../../evidence/CL-D06-029B.md) · 0e8d27f1f0c7a01462819ee126720bf2a48e64d9

**Limit**  Cached build layers on same host and no clean physical machine test
