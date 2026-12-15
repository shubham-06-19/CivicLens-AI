# Revised delivery roadmap — December 12–22, 2026

This is an 11-calendar-day window from Dec 12 through the Dec 22 submission date, inclusive. It is a high-risk hackathon plan, not a claim of committed capacity. Reassess daily against evidence. Keep final hardening protected from feature expansion.

| Date | Milestone | Exit evidence / decision |
|---|---|---|
| Dec 12 | Requirements baseline and rules/provider discovery | Requirements IDs, rules checklist, candidate source terms/access status; explicitly identify Docker and Git-email blockers. |
| Dec 13 | Architecture and feasibility spike | ARM64/container path or documented alternative; one candidate satellite acquisition path tested or blocker recorded; scope freeze. |
| Dec 14 | AOI, acquisition, and evidence contract | Small AOI can locate/download one real suitable image if access permits; metadata/provenance schema agreed. |
| Dec 15 | Water raster processing | Cloud/invalid mask and NDWI/MNDWI output compared with a reference fixture; area units and limitations recorded. |
| Dec 16 | Water persistence and API | Job and observation persist with source lineage; API returns result and failure/no-data states. |
| Dec 17 | Interactive map and first end-to-end slice | AOI → real image → water extent → persisted evidence → published API → interactive map demonstrated. |
| Dec 18 | Flood reuse | Observed event/baseline comparison and permanent-water handling; avoid forecast claims. |
| Dec 19 | Heat reuse | Product scale-factor-based LST and vegetation overlay; document sensor/mask limits. |
| Dec 20 | Nutrition evidence workflow and Intelligence boundary | Authorized synthetic/non-identifying meal evidence review; grounded answer prototype only if time and rules allow. |
| Dec 21 | Freeze features; test/security/review/evidence | Regression, security/privacy, resource and deployment checks; address critical defects only; evidence pack draft. |
| Dec 22 | Release and submission | Reproducible release/live URL, final docs/evidence, commit history and submission checklist verified. |

## Scope controls

- Protect Dec 21–22 for verification, security, deployment and evidence. Do not schedule new feature expansion in this window.
- Water is the first end-to-end slice. Flood and Heat reuse its data and map foundation.
- P1 domains are candidates for transparent deferral if P0 quality or release gates are at risk.
- If verified satellite access, Docker/ARM64 deployment, or valid AI eligibility is unavailable, document the blocker and provide a reproducible reduced demo without misrepresenting real-data capability.

## Remaining work after CL-D03-019

After all ten authenticated domain workflows pass, prioritize **nontechnical
user experience simplification**. Review the main user journeys, use plain
language for evidence and uncertainty, simplify area and observation selection,
and make review and next actions clear. Validate the revised flows with
representative users and preserve accessibility and authorization behavior.
Then complete release checks, deployment rehearsal and submission evidence.
The interface redesign remains a separate task.
