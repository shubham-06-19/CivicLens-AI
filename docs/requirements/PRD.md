# CivicLens AI Product Requirements Document

- **Product:** CivicLens AI
- **Title:** Multimodal Public Governance and Environmental Intelligence Platform
- **Tagline:** Detect problems. Verify services. Predict risks. Enable action.
- **Task:** CL-D01-002 — Discovery and Requirements Engineering
- **Status:** Discovery baseline; requirements are proposed for implementation planning, not implemented or independently validated.
- **Target submission:** December 22, 2026

## Product objective

Build a unified intelligence platform that analyzes existing satellite imagery, suitably licensed street-level imagery, and authorized uploaded photographic evidence. It should identify infrastructure defects, environmental change, and public service delivery discrepancies; present measurable findings and historical comparisons on interactive maps; and provide evidence-grounded explanations.

## Users and value

Primary users are authorized municipal analysts, inspectors, program administrators, and decision makers. The platform should help them prioritize inspections and compare evidence over time. It supports review and decision making; it does not make legal findings, certify infrastructure, or replace field verification.

## Product scope

The platform retains nine domains: Roads, Flood, Water, Heat, Nutrition, Sanitation, Education, Development, and AI Intelligence. Common services provide identity and access control, area-of-interest configuration, source acquisition, evidence provenance and storage, asynchronous jobs, geospatial processing, findings, history, maps, reporting, audit, and observability. Domain analysis rules remain within domain modules.

### Initial delivery priority

- **P0:** Water, Flood, Heat, Nutrition, AI Intelligence, and common evidence processing.
- **P1:** Roads, Sanitation, Education, and Development.
- A vertical slice should select an area, acquire real satellite imagery, calculate water surface extent, persist provenance and results, publish them through an API, and display them on an interactive map.
- Reuse this evidence and mapping foundation for Flood and Heat.

## Out of scope and claim boundaries

- No Google Maps or Street View scraping; no required citizen image uploads, manual road surveys, or survey vehicles for Roads.
- Flood, Water, and Heat analytical inputs are satellite-derived only. Flood must distinguish observed inundation, historical susceptibility, and experimental prediction; no reliable advance forecast claim without independent validation.
- Surface imagery alone does not establish water volume, drinking-water quality, or groundwater availability. Land surface temperature is not air temperature or individual heat stress.
- Meal photographs do not establish nutrition content, food safety, consumption, or number of children served. Do not collect identifiable child photographs.
- Development imagery does not establish structural integrity or exact completion percentage without supporting measurements.
- The LLM may explain retrieved evidence but must not invent measurements, forecasts, evidence, or allegations.
- Hackathon AI/runtime eligibility remains unverified against official rules.

## Product principles

1. Every finding links to source evidence, observation date, processing method, model/version where applicable, confidence/uncertainty, and limitations.
2. Automated findings support authorized human review and inspection prioritization; they are not conclusive allegations.
3. Separate shared platform capabilities from domain business rules.
4. Prefer reproducible, CPU-first and ARM64-compatible deployment with bounded concurrency and small initial areas.
5. Do not imply source-provider availability, API permission, licensing, or production readiness until verified.

## Proposed architecture and constraints

Proposed stack: Java 21 / Spring Boot / Gradle modular monolith; separate Python 3.12 / FastAPI geospatial and AI processing service; React / TypeScript; PostgreSQL / PostGIS; MapLibre; OpenCV, Rasterio and ONNX Runtime where feasibility supports them; Docker Compose and GitHub Actions. This is a proposal, not a feasibility result. Avoid Kubernetes, Kafka, Elasticsearch, paid API dependencies, and independently deployed domain microservices unless later evidence justifies a change. ARM64 compatibility, 16 GB development RAM, CPU-first operation, bounded inference concurrency, raster caching, and no unnecessary large models constrain design.

## Success measures

Measures and thresholds must be set during feasibility and acceptance planning. Candidate measures include: successful end-to-end water slice with traceable imagery; repeatable water-area output against a labeled reference; complete provenance on findings; map display and historical comparison; bounded-resource processing on the target machine; and human-review disposition of flagged evidence. No numeric success score is claimed in this baseline.

## Dependencies and unresolved decisions

- Verify current source-provider APIs, licensing, access requirements, geographic coverage, and rate limits during feasibility; none is asserted here as available.
- Confirm official hackathon rules, permitted AI runtimes, evidence-pack format, public repository requirements, and live/reproducible release requirements.
- Resolve Docker daemon access and replace the repository-local placeholder Git email before publication.
- Select license with project-owner approval; prior recommendation was MIT for simplicity, with Apache 2.0 as the patent-grant alternative.
- Select inference runtime and model only after CPU/RAM/licensing feasibility experiments.

## Requirement set

Detailed, individually traceable requirements are in [functional requirements](functional-requirements.md), [non-functional requirements](non-functional-requirements.md), [acceptance criteria](acceptance-criteria.md), and the [traceability matrix](requirements-traceability-matrix.md). Delivery and risk plans are under `docs/planning/`.
