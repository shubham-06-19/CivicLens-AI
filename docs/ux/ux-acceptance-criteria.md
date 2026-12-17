# Browser acceptance criteria

Run against the integrated stack with real authorized records. Record browser, viewport, account role, source dates and observed outcomes. No fixture values may appear as real findings.

## Shared

- At desktop and 390 px width, navigate every route by keyboard and pointer. Focus remains visible, navigation labels remain available and no horizontal page overflow occurs.
- Sign in from a deep link and return to that route through the registered callback. Sign out clears protected data. A second user cannot retrieve another user's areas, evidence or artifacts.
- Select a saved area and draw, undo, validate and save a new one. An invalid polygon explains the correction. Without a basemap, the canvas is labeled and area selection remains possible.
- Submit once, see queued/running/terminal states, and recover from a failed request without duplicate submission. Missing data is distinct from zero. Source dates, units and coverage remain visible.
- Check contrast, focus restoration, screen-reader labels, status announcements, reduced motion and a non-color legend. Charts have a text or table alternative.

## Domain checks

| Route | Browser outcome |
| --- | --- |
| Water | Choose dates, run authorized analysis, inspect extent and comparison; unknown pixels remain distinct |
| Flood | See fixed baseline/event dates and potential transitions; no forecast language |
| Heat | See surface temperature and vegetation support; no air-temperature or health-risk claim |
| Atmosphere | See regional aerosol units and insufficient-coverage state; no PM/AQI claim |
| Roads | Inspect dated attributed photo, mark a candidate and save a versioned review |
| Nutrition | Submit authorized food-only image, inspect suggestions or abstention and record human menu review |
| Sanitation | Choose authorized source or upload, inspect privacy and attribution, save a human review |
| Education | Register facility, submit permitted photo, require independent privacy approval before review |
| Development | Select project and dates, inspect supported and weak change candidates without claiming completion |
| AI Intelligence | Ask about authorized findings, open citations and available report; unsupported questions abstain |

## Role journeys

- Citizen can explore an authorized area and explain a dated finding without opening technical settings. A viewer cannot submit restricted operations.
- Municipal officer can find road and sanitation evidence and complete permitted review. Suggestions never auto-confirm.
- School administrator can submit authorized school evidence; a separate authorized reviewer handles privacy approval.
- Civic analyst can compare supported observations and download an authorized report. Insufficient evidence and cross-user access are handled safely.

Capture screenshots or test records only with approved non-sensitive data. These are proposed acceptance checks and have not yet been executed for the redesign.

## CL-D04-026 local acceptance

[Execution evidence](../../evidence/CL-D04-026.md) records authenticated route
checks at 1440, 768 and 390 px, saved-result inspection, cached Flood and Heat
submissions, keyboard focus and annotation, and assistant report download.
A formal screen-reader, contrast and assistive-technology audit remains open.
