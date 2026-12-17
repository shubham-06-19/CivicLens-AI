# Two-day frontend implementation plan

Start from one agreed commit. Each track uses its own Git worktree and branch. Track A publishes component props and token names first. Other tracks can use the contracts in [component-contracts](component-contracts.md) until that small change lands.

| Track | Owned paths | Deliverables |
| --- | --- | --- |
| A · Shared shell | frontend/src/layouts/**, pages/Dashboard.tsx, components/**, maps/CivicMap.tsx, styles/** | Light tokens, navigation, location picker, map shell, shared states and guided steps |
| B · Environment | frontend/src/features/{water,flood,heat,atmosphere,development}/** | Map-led result layouts, dates, scientific labels and comparisons |
| C · Community | frontend/src/features/{roads,nutrition,sanitation,education}/** | Photo-led flows, privacy and review forms, history and evidence |
| D · Intelligence | frontend/src/features/intelligence/** | Cited questions, sources, history and available reports |

Ownership includes tests and feature CSS within each directory. A owns shared tokens and components. B and C may import shared components and request changes through A. D owns no domain files. No track edits main.tsx, services/**, types/**, authentication, package manifests or root configuration concurrently. A designated integrator owns those files and resolves shared API changes after review.

## Sequence

1. Day 1 morning A delivers shell and minimal component interfaces. B, C and D inspect existing clients and prepare feature layouts in parallel.
2. Day 1 afternoon B and C adapt one screen each before applying patterns. D completes citation and report states. Integrator reviews contracts and navigation.
3. Day 2 morning merge A then B, C, D. Resolve shared changes centrally. Run typecheck, lint, tests and build after each merge.
4. Day 2 afternoon run browser acceptance at desktop and mobile widths with authorized and denied accounts. Fix regressions, review contrast and publish evidence.

## Priorities

Must ship navigation, area selection, clear status, result limitations, review and citation access. Defer external geocoding, new tile providers, new chart types and unsupported reports. Do not replace working APIs or introduce a paid dependency to meet the schedule.
