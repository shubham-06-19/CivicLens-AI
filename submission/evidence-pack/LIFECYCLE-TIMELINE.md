# Lifecycle timeline



Workstreams overlap. Commits identify representative deliverables.



## 1. Problem discovery

**Objective**  Frame civic evidence needs

**Work**  Recorded intended users and problem

**Decision**  Government oversight is an intended use

**Deliverable**  Product baseline

**Validation**  Requirements consistency checks

**Evidence**  [CL-D01-002.md](../../evidence/CL-D01-002.md) · df07417f411c5b8a21ad1f5588214a3a3875abdc

**Limit**  No official adoption or independent stakeholder study established



## 2. Requirements engineering

**Objective**  Define measurable scope

**Work**  Catalogued 70 functional and 15 nonfunctional requirements

**Decision**  Stable IDs and acceptance methods

**Deliverable**  Requirements and traceability matrix

**Validation**  85 of 85 catalog coverage recorded

**Evidence**  [CL-D01-002.md](../../evidence/CL-D01-002.md) · df07417f411c5b8a21ad1f5588214a3a3875abdc

**Limit**  Initially proposed, implementation status varies



## 3. Repository initialization

**Objective**  Establish governed workspace

**Work**  Created Git layout, ignore rules and evidence conventions

**Decision**  Keep credentials and generated data outside Git

**Deliverable**  Repository hierarchy and AGENTS.md

**Validation**  Structure and whitespace checked

**Evidence**  [CL-D01-001-FIX.md](../../evidence/CL-D01-001-FIX.md) · 26bbc5dccec2d3c1170c45cc5095869d7537e3d2

**Limit**  License pending owner decision



## 4. Environment assessment

**Objective**  Identify runtime blockers

**Work**  Inspected host tools and isolated Python environment

**Decision**  Use container runtime versions and preserve host software

**Deliverable**  Environment assessment and smoke checks

**Validation**  GeoTIFF float precision failure corrected and regression passed

**Evidence**  [CL-D01-003A.md](../../evidence/CL-D01-003A.md) · e9d5dc9427be42eb6ddbd2700cf62d314dde39f3

**Limit**  Docker initially inaccessible and Python 3.9 was a PoC environment



## 5. Satellite feasibility

**Objective**  Test real observations

**Work**  Queried Sentinel-2, acquired windows, compared water and tested SAR and thermal workflows

**Decision**  Replace inaccessible SAR source and incompatible geometry

**Deliverable**  Water, Flood and Heat PoCs and source manifests

**Validation**  21 historical tests and 50 satellite tests at Heat closure

**Evidence**  [CL-D01-003G.md](../../evidence/CL-D01-003G.md) · df62811fe79f7272c616cb370f11441cec33033a

**Limit**  Flood exploratory with no independent accuracy validation and Heat measures surface temperature



## 6. Visual feasibility

**Objective**  Evaluate CPU visual tools

**Work**  Benchmarked DINOv2 on 20 attributed street images and duplicate variants

**Decision**  Defer domain classifiers without labels

**Deliverable**  Embedding adapter and benchmark

**Validation**  384-dimensional CPU embeddings and offline reload verified

**Evidence**  [CL-D01-004.md](../../evidence/CL-D01-004.md) · cf0d15cfc1c7ec6487f5c042ee805e4735df1dd7

**Limit**  No validated defect or food classification



## 7. Architecture and contracts

**Objective**  Define boundaries for parallel work

**Work**  Designed modular backend, private processor, spatial storage and API contracts

**Decision**  Postgres jobs, Flyway and explicit domain interfaces

**Deliverable**  HLD, detailed design and freeze

**Validation**  Contract review and ownership matrix

**Evidence**  [CL-D01-005C.md](../../evidence/CL-D01-005C.md) · 05207b5a5c7641f4c9d208d32a04d606f80d3603

**Limit**  Java 21 and Gradle proposal later amended to Java 25 and Maven



## 8. Parallel foundation

**Objective**  Implement shared infrastructure

**Work**  Merged backend, processor and frontend tracks

**Decision**  Separate ownership and integration gate

**Deliverable**  Spring Boot, FastAPI and React foundation

**Validation**  Authenticated diagnostic with PostGIS and artifact persistence

**Evidence**  [CL-D01-006D.md](../../evidence/CL-D01-006D.md) · adf1012aa452673086c05370feecfe91c4de2f25

**Limit**  Diagnostic is not scientific analysis



## 9. Environmental domains

**Objective**  Integrate scientific workflows

**Work**  Implemented Water, Flood, Heat and Atmosphere vertical slices

**Decision**  Respect valid coverage and exploratory status

**Deliverable**  Four domain APIs and dashboards

**Validation**  Authenticated workflows after OIDC correction

**Evidence**  [CL-D02-011-R2.md](../../evidence/CL-D02-011-R2.md) · 1c637d586ff9c69994a5b01da4b437e5ff42454b

**Limit**  Cached inputs and sparse atmospheric support limit claims



## 10. Community domains

**Objective**  Support human-assisted observation

**Work**  Integrated Nutrition, Roads, Sanitation, Education and Development

**Decision**  Require attribution, privacy approval and review

**Deliverable**  Domain workflows and persistence

**Validation**  Authenticated batch acceptance

**Evidence**  [CL-D03-019.md](../../evidence/CL-D03-019.md) · c669dad476d1fabc92b2a2d09555cb58a7183f15

**Limit**  No validated automatic defects or food identification



## 11. AI intelligence

**Objective**  Ground answers in authorized findings

**Work**  Implemented scoped retrieval, citations and reports

**Decision**  Deterministic fallback and abstention

**Deliverable**  Intelligence service

**Validation**  Cross-domain authorization and citation checks

**Evidence**  [CL-D03-014.md](../../evidence/CL-D03-014.md) · fdb5cf55fb3fd9c6f9eed9558e2632f4f0b89e1a

**Limit**  Initial live local model verification pending



## 12. Complete integration

**Objective**  Verify all domains together

**Work**  Registered final domain operations and checked artifacts

**Decision**  Preserve review and owner boundaries

**Deliverable**  Unified application

**Validation**  Ten-domain authenticated runtime acceptance

**Evidence**  [CL-D03-019.md](../../evidence/CL-D03-019.md) · c669dad476d1fabc92b2a2d09555cb58a7183f15

**Limit**  Human-assisted evidence and exploratory findings



## 13. Visual and language enhancements

**Objective**  Evaluate optional inference

**Work**  Added OWL-ViT suggestions and Qwen claim ordering

**Decision**  Unconfirmed suggestions and bounded claim permutations

**Deliverable**  CPU adapters and validation

**Validation**  Real local Qwen and OWL abstention checks

**Evidence**  [CL-D04-023.md](../../evidence/CL-D04-023.md) · 3f55730f16bc37c10483f00a72d5faa2f4582491

**Limit**  Visual accuracy not evaluated and visual overlay excluded



## 14. Scientific reliability

**Objective**  Expose coverage and uncertainty

**Work**  Compared enhanced methods on real cached observations

**Decision**  Reject unsupported aggregate trends and retain diagnostics

**Deliverable**  Domain reliability fields and maps

**Validation**  87 processor tests and 57 artifact checks recorded

**Evidence**  [CL-D04-022.md](../../evidence/CL-D04-022.md) · 5739408756752e2716ef7c3eee40a27b96634926

**Limit**  No independent scientific accuracy validation



## 15. Nontechnical UX design

**Objective**  Make workflows accessible

**Work**  Audited routes and specified navigation, components and journeys

**Decision**  Map-first, progressive disclosure and plain language

**Deliverable**  Design system and acceptance criteria

**Validation**  Design review and source audit

**Evidence**  [CL-D04-024.md](../../evidence/CL-D04-024.md) · 02284258460e483229dc446afb550f72bc2aeb07

**Limit**  Design evidence alone does not establish usability



## 16. Parallel frontend

**Objective**  Implement shared shell and domain UX

**Work**  Merged shell, environmental, community and assistant tracks

**Decision**  Preserve API and review boundaries

**Deliverable**  Responsive domain workspaces

**Validation**  Authenticated runtime and responsive checks

**Evidence**  [CL-D04-026.md](../../evidence/CL-D04-026.md) · 840730bba200d9e9d1c03038f40483227c3db7ef

**Limit**  Formal assistive technology review remains open



## 17. Security remediation

**Objective**  Review local release risks

**Work**  Audited dependencies, provider controls and authorization; fixed defects

**Decision**  Restrict deployment and exclude visual overlay

**Deliverable**  Security disposition and tests

**Validation**  Bounded dependency and access checks

**Evidence**  [CL-D05-027B.md](../../evidence/CL-D05-027B.md) · ba6b1e82c38a9c101934d94653f3b6e705e4a3cb

**Limit**  Residual advisories and incomplete OS coverage



## 18. Performance and reliability

**Objective**  Measure bounded local behavior

**Work**  Sampled resource use and tested recovery and browser routes

**Decision**  Keep inference serialized and local

**Deliverable**  Benchmark and recovery records

**Validation**  281 final tests and 33 browser checks

**Evidence**  [CL-D05-028.md](../../evidence/CL-D05-028.md) · 95c4f98772929ef1f5a1f1dc4a28af827e878271

**Limit**  Ten resource samples on one host and no load guarantee



## 19. Feature freeze

**Objective**  Set release baseline

**Work**  Recorded final tests, migrations and artifact checks

**Decision**  Freeze local authenticated profile

**Deliverable**  Acceptance report

**Validation**  281 passed, zero failures or skips

**Evidence**  [CL-D05-028.md](../../evidence/CL-D05-028.md) · 95c4f98772929ef1f5a1f1dc4a28af827e878271

**Limit**  Public hosting unsupported



## 20. Release packaging

**Objective**  Make evaluator workflow repeatable

**Work**  Built resumable real-photo loader, scripts and guides

**Decision**  Keep independent reviewer and separate optional model setup

**Deliverable**  Source archive and release documentation

**Validation**  18 focused tests and archive checksum verified

**Evidence**  [CL-D06-029A.md](../../evidence/CL-D06-029A.md) · b4e7815f7ae818f111a99a8538ec5d6c69905036

**Limit**  License and credential rotation remain owner decisions



## 21. Independent installation

**Objective**  Verify extracted source

**Work**  Built fresh project with new credentials and volumes; ran browser and repeat checks

**Decision**  Preserve existing volumes and use unique ports

**Deliverable**  Independent acceptance record

**Validation**  Four successful demo jobs and 14 artifact paths verified

**Evidence**  [CL-D06-029B.md](../../evidence/CL-D06-029B.md) · 8e62b800718655a92a312f2991b9115bbf808a6e

**Limit**  Cached build layers on same host and no clean physical machine test
