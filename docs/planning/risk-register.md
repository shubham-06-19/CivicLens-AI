# Risk register

Likelihood/impact are initial qualitative judgments for planning, not measured probabilities. Owners are roles to assign, not named commitments. Revisit daily through submission.

| ID | Risk | Likelihood / impact | Mitigation and trigger | Owner | Status |
|---|---|---|---|---|---|
| CL-RISK-001 | Docker daemon is inaccessible on the development machine. | High / High | Resolve authorized daemon access or use a verified ARM64-compatible alternative environment; trigger: no container spike by Dec 13. | Platform lead | Open |
| CL-RISK-002 | Repository Git email remains placeholder, affecting attribution/publishing. | High / Medium | Replace with owner-provided valid email before public push; do not alter without owner value. | Repository owner | Open |
| CL-RISK-003 | Satellite source access, terms, geographic coverage, or API behavior prevents real-data slice. | Medium / Critical | Verify provider docs and a real small-AOI retrieval by Dec 13–14; retain a transparently labeled fixture fallback. | Data lead | Open |
| CL-RISK-004 | 11-day window is insufficient for nine production-ready domains. | High / High | Focus P0 water slice then Flood/Heat/Nutrition/Intelligence; transparently defer P1; freeze features Dec 20. | Product lead | Open |
| CL-RISK-005 | AI runtime/model is ineligible under official hackathon rules. | Medium / High | Verify official rules before model integration; keep rule status unresolved until documentary confirmation. | Product/compliance lead | Open |
| CL-RISK-006 | CPU/RAM constraints make AI/raster processing too slow or unstable. | Medium / High | Small AOI, windowed raster IO, caching, bounded concurrency, benchmark early; avoid large model downloads. | Processing lead | Open |
| CL-RISK-007 | Cloud, resolution, revisit timing, or sensor differences reduce measurement quality. | High / High | Report valid coverage and uncertainty, select appropriate products, compare with independent reference, withhold unsupported results. | Geospatial lead | Open |
| CL-RISK-008 | Imagery license/provider terms restrict analysis, caching, display, or redistribution. | Medium / High | Review terms and record license before enabling connector; do not scrape or redistribute by default. | Data/compliance lead | Open |
| CL-RISK-009 | Photographs contain children or other sensitive personal data. | Medium / Critical | Prohibit identifiable child images, minimize uploads, use synthetic tests, enforce access/retention controls and review. | Security/privacy lead | Open |
| CL-RISK-010 | CV/LLM false positives create misleading allegations or unjustified priorities. | Medium / Critical | Candidate language, source grounding, uncertainty, human review, adversarial evaluation; no unsupported claims. | AI/product lead | Open |
| CL-RISK-011 | Inference/model weights exceed storage or license constraints. | Medium / High | Defer selection/download until CPU, RAM, licensing, and official eligibility experiments pass. | AI lead | Open |
| CL-RISK-012 | Deployment/release work is squeezed out by feature expansion. | High / High | Protect Dec 21–22, freeze scope and enforce release gates. | Release lead | Open |
| CL-RISK-013 | Infrastructure code accumulates domain-specific business rules. | Medium / Medium | Keep rules in domain modules; architecture review and dependency checks. | Architecture lead | Open |
| CL-RISK-014 | Hackathon submission evidence, public repo, meaningful history, or live/reproducible release is incomplete. | Medium / Critical | Verify official checklist and maintain evidence throughout; run submission dry-run Dec 21. | Submission owner | Open |
