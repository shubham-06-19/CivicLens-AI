# ADR-001: Java modular monolith with domain-owned modules

- Status: Proposed
- Context: Nine domain workstreams need concurrent ownership, while hackathon delivery favors one deployable business API and clear transaction/security boundaries.
- Decision: Use Spring Boot/Gradle modular monolith. Domain packages own logic and persistence; cross-domain access is through explicit public contracts. Shared infrastructure is generic only. Python is a separate computation service.
- Consequences: One API deployment and simpler business transactions; package boundaries need architecture tests and review. Domain modules can be split later only with evidence and a migration plan.
- Requirements: CL-COMMON-FR/NFR; all nine domain FR groups. This ADR does not indicate implementation.
