# CivicLens AI — submission form answers

Field names and limits were not found in the repository. Use the concise version for short fields and the extended version where space permits. The text below is copy-ready. Links and publication permissions remain pending.

## Project name

CivicLens AI

## Tagline

Towards a Unified Source of Civic Truth for Government Authorities

## Elevator pitch

**Concise**

A map-first civic intelligence workspace that connects dated observations, human review and cited evidence for informed government oversight.

**Extended**

CivicLens AI brings geospatial observations and authorized photographs into one traceable workspace. Government teams can inspect sources, compare supported observations, record human reviews and ask questions grounded in stored findings. The system exposes uncertainty and can abstain when evidence is insufficient.

## Problem

**Concise**

Civic evidence is scattered across departmental reports, maps and photographs. Officials need a clearer way to verify what was observed, where, when and with what limitations.

**Extended**

Environmental observations, infrastructure photographs and welfare records often sit in separate systems. A decision-maker may need to reconcile different dates, locations and evidence standards before requesting an inspection. Missing coverage can be mistaken for a finding, and a photograph can be mistaken for proof. CivicLens addresses the need for an inspectable record of sources, uncertainty and human review.

## Solution

**Concise**

CivicLens unifies authorized observations, background analysis, evidence and review in a map-first workspace. Ask CivicLens cites stored findings and abstains when support is insufficient.

**Extended**

Users select an area and inspect available observations, dates, coverage and limitations. Background jobs produce findings and artifacts with provenance. Reviewers can record judgments on authorized photographs. Grounded questions retrieve permitted findings and link claims to evidence, with a deterministic fallback if optional local language inference is unavailable or invalid.

## Target users

Municipal and district officers, environmental and public works teams, education and welfare administrators, and civic analysts. These are intended users. No official adoption or endorsement is claimed.

## Domains

Water, Flood, Heat, Atmosphere, Roads, Nutrition, Sanitation, Education, Development and AI Intelligence. Water compares observed extent. Flood presents potential inundation candidates. Heat shows surface temperature and vegetation context. Atmosphere shows regional aerosol observations. Roads, sanitation, education and nutrition support human review of approved photographs. Development compares visible change with declared milestones. AI Intelligence retrieves authorized findings and evidence.

## Innovation and potential impact

**Concise**

The platform connects place, time, source, uncertainty and review in a shared evidence trail. This could help teams prioritize inspections and explain decisions with traceable records.

**Extended**

CivicLens makes the limits of observations visible alongside results. Satellite coverage, photo permissions, review decisions and citations remain inspectable across domains. This design could support more consistent follow-up and cross-department discussion. It has not established government adoption, measured savings or independent scientific accuracy.

## How Codex was used

Codex assisted with requirements, architecture, implementation, debugging, testing, browser checks, integration and release documentation across 21 documented lifecycle stages. Recorded examples include GeoTIFF precision debugging, SAR geometry assessment, OIDC callback corrections and release-loader verification. The owner supplied priorities, approvals and some manual environment and test steps. Separate branches and merges are documented, with no claim of autonomous agent orchestration.

## Codex capabilities and fit

Repository inspection informed scoped changes. Shell execution and focused tests exposed failures. Git worktrees and contract boundaries supported separate implementation tracks. Browser checks verified authenticated routes. Evidence and scripts made release checks reproducible. The [capability map](../evidence-pack/CODEX-CAPABILITIES.md) links examples to execution records and distinguishes owner actions.

## Model and reasoning-effort discipline

The ledger records model names for some tasks and generic Codex entries for others. The owner reports Medium effort for much implementation and High for selected architecture, UX and security work. Per-task effort is largely unavailable, so these settings are not verified task by task. Scoped fixes and reuse of cached observations limited repeated work. No token, cost or savings figures are claimed. Application inference is separate from development assistance. Sarvam was used externally for the supplied video narration.

## Working result

At feature freeze, 281 automated tests passed with zero failures or skips. Twelve migrations, 33 authenticated browser checks and 60 artifact integrity checks were recorded separately. A fresh source extraction with new credentials and database on the same host completed four demonstration jobs and checked 14 artifact retrieval paths. Cached build layers were reused. The local demonstration includes human-review paths, citations and abstention.

## Installation

On a trusted local machine with Docker Compose v2+ and Python 3.9+, run `./scripts/release/setup.sh`, `./scripts/release/start.sh`, `./scripts/release/load-demo.sh --download-inputs` and `./scripts/release/verify.sh` from the extracted source directory. Open http://localhost:5173 and read local login credentials privately from `.env`. Follow School meals, School facilities and Ask CivicLens. Stop with `./scripts/release/stop.sh` to preserve data. Initial builds and approved photo downloads need internet. ARM64 requires AMD64 emulation for PostGIS.

## Limitations

Flood and Heat remain exploratory. Surface temperature is not air temperature or personal exposure. Aerosol optical thickness is not surface PM or AQI, and sparse coverage can prevent trend assessment. Visual suggestions and similarity do not establish defects or food identity. Demonstration menus, locations and scripted reviews are illustrative. Independent accuracy, public hosting and city-scale capacity remain unverified.

## Future roadmap

A proposed city pilot would establish data permissions, independent reference validation, review protocols and measures of inspection usefulness. A proposed national phase would assess regional data agreements, interoperable provenance, federated authorization, capacity and governance. Neither phase has been deployed.

## Submission links

- Repository or source archive URL — pending owner publication approval.
- Demonstration video URL — pending upload and access verification.
- Government presentation URL — pending upload if required.
- Codex evidence pack URL — pending upload or approved repository access.
