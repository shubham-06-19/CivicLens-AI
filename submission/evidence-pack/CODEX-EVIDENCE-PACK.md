# CivicLens AI | Codex Evidence Pack

## Purpose

CivicLens is designed to help government authorities, municipal corporations, district administrations, public works departments, environmental authorities and education departments inspect civic observations together. The intended use is independent verification, administrative oversight and informed governance. No government adoption, endorsement or legal authority is claimed.

The local application combines geospatial observations, attributed photographs, human review and evidence-grounded answers. Its ten domains are Water, Flood, Heat, Atmosphere, Roads, Nutrition, Sanitation, Education, Development and AI Intelligence. An authenticated Spring Boot API owns jobs and evidence. Python performs computation. React and MapLibre present findings backed by PostgreSQL/PostGIS.

## Development record

The [timeline](LIFECYCLE-TIMELINE.md) reconstructs 21 stages from requirements through independent installation. Workstreams overlapped. The original architecture proposal changed from Java 21 and Gradle to Java 25 and Maven after environment alignment. Separate backend, processor and frontend branches were integrated before domain work. Subsequent domain and UX branches were merged and tested against shared contracts.

The process included failed attempts. Docker access was initially unavailable, the Planetary Computer SAR assets returned 404, the first EOS-04 pair had incompatible incidence angles, and a Water float32 assertion failed. The team used a supported alternative SAR source, selected a better baseline and corrected numerical tolerance and validity handling. OIDC callback registration and a cached Heat test were corrected during integration. Evidence records preserve the limits of these checks.

## Codex use

Recorded work includes repository inspection, requirements and architecture documentation, implementation, focused tests, shell commands, debugging, Git integration, browser checks and release automation. The [capability map](CODEX-CAPABILITIES.md) identifies examples and boundaries. Worktree and merge records establish separate tracks. They do not establish a particular autonomous agent orchestration feature. Owner-operated commands and decisions are identified where recorded.

## Model discipline

The owner reports GPT-6 Medium for much implementation and High for selected architecture, UX and security work. Individual settings are not established by that statement. The [model review](MODEL-AND-REASONING-DISCIPLINE.md) distinguishes owner reports from recorded model names and unknown effort. No token counts, costs or session durations are inferred. Focused fixes and reuse of validated inputs reduced repeated work. The rationale for these choices is a retrospective interpretation unless a task record states otherwise.

## Application AI

DINOv2 provides CPU embeddings and similarity, with SHA-256 and perceptual hashing for duplicate triage. OWL-ViT produces unconfirmed suggestions and frequently abstained. Qwen2.5-1.5B-Instruct Q4_K_M orders approved stored claims in a private CPU runtime. Citation and numerical validation constrain output. Deterministic answers remain the default fallback. Visual inference is excluded from the default release because of residual dependency risks. Domain classification remains unvalidated. See [application evaluation](APPLICATION-AI-EVALUATION.md).

## Engineering and verification

The final feature-freeze regression recorded 81 backend, 123 processor and 77 frontend tests. The total was 281 passed with zero failures or skips. Twelve migrations, 33 authenticated browser checks and 60 artifact integrity checks were recorded. These checks have different purposes and are not additional unit tests.

Release work added 12 focused loader tests and six setup tests, making 18 focused packaging tests in the later run. Four fresh demo jobs and 14 artifact retrieval paths passed. The independent extraction used fresh credentials and volumes on the existing ARM64 host. Setup and source build/start took 106.51 seconds with cached layers. First demo load took 20.64 seconds and replay 1.90 seconds. No separate physical machine or fully uncached build was tested.

## Judging evidence

The judging categories are Lifecycle Coverage and Depth, Codex Capability Use and Fit, Model and Reasoning-Effort Discipline, Working Result and Engineering Craft, and Problem Worth Solving and Originality. Their supplied weights are 30, 25, 20, 15 and 10 marks respectively. [Judging traceability](JUDGING-TRACEABILITY.md) maps claims to evidence and gaps. No competition score is assigned.

## Boundaries

Flood and Heat remain exploratory. Atmospheric optical thickness is not surface PM or AQI. Image similarity and suggestions do not establish food identity or defects. Human review and privacy approval remain required. Public hosting is unsupported. Project licensing, rotation of previously exposed credentials and historical privacy and notice review remain owner decisions. [Limitations](LIMITATIONS.md) lists the remaining gaps.

## Evidence access

The repository [evidence index](../../evidence/evidence-index.md), [requirements matrix](../../docs/requirements/requirements-traceability-matrix.md) and [release acceptance](../../evidence/CL-D06-029B.md) provide the underlying records. [Evidence index](EVIDENCE-INDEX.md) lists the principal sources. The [verification summary](VERIFICATION-SUMMARY.md) preserves test scope and measurement conditions.

## Lifecycle at a glance

1. Discovery framed government oversight as an intended use.
2. Requirements defined 70 functional and 15 nonfunctional entries.
3. Repository setup established source and evidence conventions.
4. Environment checks identified runtime and Docker limitations.
5. Real satellite experiments tested access, calibration and valid coverage.
6. Visual feasibility measured CPU embeddings and duplicate behavior.
7. Architecture froze interfaces and ownership for parallel work.
8. Foundation branches delivered jobs, authentication and shared services.
9. Environmental workflows integrated Water, Flood, Heat and Atmosphere.
10. Community workflows added Roads, Nutrition, Sanitation, Education and Development.
11. Intelligence connected authorized findings to citations and reports.
12. Unified integration verified all ten domains.
13. Visual and language enhancements added constrained optional inference.
14. Scientific reliability work surfaced uncertainty and insufficient coverage.
15. UX design translated technical workflows into plain language.
16. Frontend tracks implemented and integrated the shared experience.
17. Security remediation established a restricted local release profile.
18. Performance and recovery checks measured the tested configuration.
19. Feature freeze recorded the final regression and browser results.
20. Release packaging supplied repeatable setup and a real-photo loader.
21. Independent installation verified a fresh extraction and database on the existing host.

The [timeline](LIFECYCLE-TIMELINE.md) records each stage's objective, activity, decision, deliverable, validation, commit and limitation.

## Evidence interpretation

The strongest evidence for lifecycle depth is the trace from requirements through real-data experiments, contract freeze, integration and release acceptance. Codex capability evidence combines recorded commands, source changes, debugging and Git history. The model discipline evidence is less complete because historical effort settings were rarely recorded. The owner's broad Medium and High report is not a per-task execution record.

The working result has a reproducible local demonstration with independently scoped review and grounded answers. The intended civic problem is the fragmentation of observations and evidence across departments. The design brings distinct sources into a shared workflow with provenance and explicit uncertainty. Its originality is a design proposition supported by the implementation, with no independent comparative market study.

## Reference guide

- Requirements and decisions are linked in [the evidence index](EVIDENCE-INDEX.md).
- [Model review](MODEL-AND-REASONING-DISCIPLINE.md) separates recorded names, owner reports and unknown settings.
- [Engineering decisions](ENGINEERING-DECISIONS.md) records failures and corrective actions.
- [Verification](VERIFICATION-SUMMARY.md) separates overlapping test runs and measured conditions.
- [Judging traceability](JUDGING-TRACEABILITY.md) maps each supplied category to claims and limitations.

## Publication history

Public commit identifiers are sanitized equivalents. See [commit mapping](../../docs/release/commit-mapping.json). Original test and release conditions remain as recorded.

Understand requirements, Plan architecture, Build modules, Test acceptance, Review security, Document evidence, Ship the release and Automate CI and loaders are mapped to the timeline.
