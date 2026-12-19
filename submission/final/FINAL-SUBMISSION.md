# CivicLens AI

**Towards a Unified Source of Civic Truth for Government Authorities**

## One-line description

CivicLens AI brings geospatial observations, attributed photographs and human-reviewed evidence into one workspace for informed government oversight.

## Short description

CivicLens AI helps government teams inspect civic evidence across departments in one map-first workspace. It brings together water, flood, heat, atmosphere, roads, nutrition, sanitation, education, development and evidence-grounded AI intelligence. Officials can review dated observations, inspect sources and limitations, record human judgments and download reports. Ask CivicLens cites authorized findings and abstains when evidence is insufficient. The working local application includes authenticated workflows, provenance and access controls. Satellite findings can be exploratory, and photographs support review rather than automatic confirmation. CivicLens is a decision-support prototype designed to help teams prioritize verification and make their reasoning traceable.

## Detailed description

Government teams may need to connect environmental observations, infrastructure photographs and welfare records held in different systems. Without a shared view of place, time and provenance, it is difficult to see what was observed, what remains unknown and what deserves a follow-up inspection.

CivicLens AI brings these records into a map-first, authenticated workspace. Users can select an area, inspect saved observations, compare dates where supported and review evidence alongside its source and limitations. Background jobs run scientific processing separately from the user interface. The application records findings, artifacts, provenance and review decisions, with access controlled by role and ownership.

Ten integrated domains cover Water, Flood, Heat, Atmosphere, Roads, Nutrition, Sanitation, Education, Development and AI Intelligence. Satellite workflows expose valid coverage and uncertainty. Flood outputs are exploratory candidates, while surface temperature and aerosol observations retain their measurement limits. Photographic workflows support authorized human review. A meal image does not prove consumption or nutritional adequacy, and a street photograph alone does not confirm a defect.

Ask CivicLens retrieves authorized stored findings and links answers to their evidence. It can abstain when the available records cannot support a question. An optional local language model orders approved claims, with validation and a deterministic fallback. It does not create new measurements or replace an official's judgment.

Codex supported work from requirements and architecture through implementation, debugging, integration, testing and release documentation. The project records 21 lifecycle stages and 281 passing automated tests at feature freeze. A separate fresh-source installation on the same host used new credentials and a database, completed four demonstration jobs and checked 14 artifact retrieval paths. Cached build layers were reused.

The result is a reproducible local evaluation application. Its potential value is more traceable inspection planning and cross-department review. Government adoption, independent scientific accuracy and city- or national-scale operation have not been established.

## Problem

Departmental reports and observations can be fragmented by location, date and format. Officials need to know which evidence is current, which areas were actually observed and which claims require a person to verify them.

## Proposed solution

Bring authorized observations into a common geographic workspace. Preserve source dates, licensing, coverage and uncertainty; connect findings to evidence; allow human reviews and exportable reports. Use background processing and scoped access to keep the workflow inspectable.

## Intended users

- Municipal officers and district administrators can prioritize follow-up inspections.
- Environmental and public works teams can inspect dated spatial and street-level evidence.
- Education and welfare administrators can review approved facility and meal photographs.
- Civic analysts can compare authorized findings and prepare cited summaries for decision-makers.

## Ten intelligence domains

| Domain | What the workspace supports |
| --- | --- |
| Water | Compare observed water extent across dates while excluding invalid coverage. Thresholds are exploratory. |
| Flood | Inspect potential newly inundated areas from compatible radar observations. Independent accuracy is not validated. |
| Heat | Review relative land-surface temperature and vegetation context. Surface temperature is distinct from air temperature or personal exposure. |
| Atmosphere | Inspect regional aerosol observations and coverage. Optical thickness is not surface particulate concentration or AQI. |
| Roads | Review dated, attributed street photographs and record visible candidates or insufficient evidence. |
| Nutrition | Compare authorized meal photographs with a declared menu through human review. Recognition and nutritional adequacy are unvalidated. |
| Sanitation | Review approved photographs of visible sanitation conditions and record inspection judgments. |
| Education | Review privacy-approved facility photographs and document uncertain or visible concerns. |
| Development | Compare visible landscape changes with declared milestones. Change alone cannot establish completion or expenditure. |
| AI Intelligence | Retrieve authorized findings, cite evidence, generate reports and abstain when support is insufficient. |

## Differentiation and potential impact

The design joins observations, coverage, review and provenance in one workflow. A reviewer can inspect the evidence behind a claim and see where the record is incomplete. This could help departments prioritize field verification and explain why a follow-up was requested. No government endorsement, measured administrative savings or independent market superiority is claimed.

## Codex across the lifecycle

The recorded lifecycle runs from discovery and requirements through feasibility, architecture, independent implementation tracks, integration, UX, security, performance, release packaging and installation acceptance. Codex assisted with repository inspection, code and test changes, shell execution, failure diagnosis, browser checks and documentation. For example, records show a GeoTIFF precision correction, SAR access and geometry blockers, and OIDC callback fixes. Separate branches and merges are documented; autonomous agent orchestration is not established.

The development ledger records some model names, while many exact revisions and reasoning-effort settings are unavailable. The owner reports Medium for much implementation and High for selected architecture, UX and security work. Those settings are not verified per task. Focused corrections and reuse of cached inputs kept work bounded; token, cost and savings measurements are unavailable. Sarvam generated the supplied narration externally. The synchronized video used local transcription and editing, separate from application development.

## Working result

The local application uses Java 25/Maven and Spring Boot, Python/FastAPI, React/TypeScript with MapLibre, PostgreSQL/PostGIS, Flyway, OIDC/PKCE and Docker Compose. It supports durable jobs, scoped artifacts, evidence, findings, reviews and citations. Feature freeze recorded 81 backend, 123 processor and 77 frontend tests passing, with zero failures or skips. Twelve migrations, 33 authenticated browser checks and 60 artifact integrity checks were recorded separately.

Independent installation used a fresh source extraction, credentials and database on the existing host. It reused cached image layers. Four demo jobs succeeded and 14 artifact retrieval paths passed integrity and access checks. A real-photo loader supports repeatable local review with explicitly illustrative context and scripted reviews.

## Install and demonstrate

From the extracted source directory, with Docker Compose v2 and Python 3.9+ available

```sh
./scripts/release/setup.sh
./scripts/release/start.sh
./scripts/release/load-demo.sh --download-inputs
./scripts/release/verify.sh
```

Open the local application at http://localhost:5173 and sign in using the local credentials generated by setup. Read credentials privately from `.env`. The demo guide walks through School meals, School facilities and Ask CivicLens, including a supported answer and an abstention. Stop with `./scripts/release/stop.sh`, which preserves data. Initial builds and approved photo downloads require internet access. ARM64 hosts need AMD64 emulation for PostGIS.

See [quickstart](../../docs/release/QUICKSTART.md), [demo guide](../../docs/release/DEMO-GUIDE.md) and [installation](../../docs/release/INSTALLATION.md).

## Limitations and proposed roadmap

CivicLens is a trusted local evaluation prototype. Flood and Heat are exploratory, atmospheric coverage can be sparse, and visual domain classification is unvalidated. Human review remains necessary. Source permissions vary. Optional local inference and the excluded visual overlay have separate restrictions. Public hosting and independent scientific accuracy validation are not established.

For a city pilot, seek authorized datasets, define local review protocols, validate against independent reference observations and measure inspection outcomes with participating teams. For a national-scale proposal, evaluate regional data agreements, interoperable provenance, federated access, capacity, security and governance with the responsible agencies. These are future steps, subject to validation and approval.

## Evidence

See the [Codex evidence pack](../evidence-pack/CODEX-EVIDENCE-PACK.md), [judging traceability](../evidence-pack/JUDGING-TRACEABILITY.md), [feature-freeze acceptance](../../evidence/CL-D05-028.md) and [independent installation](../../evidence/CL-D06-029B.md). The [submission checklist](SUBMISSION-CHECKLIST.md) identifies pending publication decisions and links.

## Judging alignment

| Criterion | Evidence to inspect |
| --- | --- |
| Lifecycle Coverage and Depth · 30 | The [21-stage timeline](../evidence-pack/LIFECYCLE-TIMELINE.md) traces discovery, requirements, feasibility, contracts, implementation, acceptance and independent installation. |
| Codex Capability Use and Fit · 25 | The [capability map](../evidence-pack/CODEX-CAPABILITIES.md) links repository inspection, code changes, focused debugging, shell tests, Git integration and browser checks to task records. |
| Model and Reasoning-Effort Discipline · 20 | The [model review](../evidence-pack/MODEL-AND-REASONING-DISCIPLINE.md) distinguishes ledger entries, owner-reported settings and unknown effort. Task fit is partly retrospective. |
| Working Result and Engineering Craft · 15 | [Feature-freeze acceptance](../../evidence/CL-D05-028.md) and [independent installation](../../evidence/CL-D06-029B.md) record the scope of tests, migrations, authorization and artifact checks. |
| Problem Worth Solving and Originality · 10 | The [product evidence](../../evidence/CL-D01-002.md) and [integration record](../../evidence/CL-D03-019.md) show the intended civic problem and the implemented evidence and review workflow. |

The [judging traceability](../evidence-pack/JUDGING-TRACEABILITY.md) provides additional references and limitations. The marks are the supplied category weights, not a predicted score.
