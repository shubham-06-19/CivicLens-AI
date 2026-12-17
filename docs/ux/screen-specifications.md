# Screen specifications

Wireframes describe layout, not real observations. Bracketed values are populated only from authorized responses.

## Explore

```text
┌ CivicLens     Explore / [selected area]              Account ┐
│ Explore       Understand your area                           │
│ Investigate   [Choose saved area ▾] [Draw area]               │
│  Water        ┌─────────────────────────┬──────────────────┐ │
│  Flood        │                         │ Investigate      │ │
│  Heat         │      Interactive map    │ [Choose topic]   │ │
│  ...          │      [area boundary]    │ [View analysis]  │ │
│ Ask CivicLens │      [legend + source]  │ Recent findings  │ │
│               └─────────────────────────┴──────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

No invented counts. With no selected area, show the selection action. Without a configured basemap, show the coordinate canvas notice.

## Guided analysis

```text
[Explore] / [Topic]              [Area: change]
1 Location ✓  ──  2 Observation  ──  3 Results
┌──────────────────────────────┬───────────────────────┐
│ [Map and selected boundary]  │ Available dates       │
│                              │ [From] [To]           │
│                              │ ▸ Advanced settings   │
│                              │ [Start analysis]      │
└──────────────────────────────┴───────────────────────┘
```

Date fields become fixed observation labels for fixed-source workflows. While running, show queued/running status and progress when supplied. Offer cancellation only when the job endpoint allows it.

## Results and evidence

```text
[Topic] / [Area]             [Observation date]
[Exploratory result]   [Coverage and limitations]
┌──────────────────────────────┬───────────────────────┐
│ Map   [Layer ▾]              │ What was observed    │
│                              │ [value + unit]       │
│ [Legend including unknown]   │ [Evidence ▾]         │
└──────────────────────────────┴───────────────────────┘
[Compare observations]    [Download available report]
```

Evidence opens dated sources, attribution and authorized artifact links. Missing data is distinct from a measured zero. Hide unsupported downloads and comparisons.

## Photo review

```text
[Area / Institution]      [Observation date]
┌──────────────────────────────┬───────────────────────┐
│ Authorized photo + marks     │ Review suggestions   │
│ [Zoom / mark candidate]      │ [Suggested / abstain]│
│                              │ [Confirm / correct / │
│                              │  defer + reason]     │
└──────────────────────────────┴───────────────────────┘
```

Show rights and privacy checks before upload. Keep independent privacy approval where required. No suggested label becomes a finding without the existing review flow.

## Ask CivicLens

```text
[Selected area]   Ask CivicLens
[ Question about available observations             ]
[ Ask ]
[ Answer or insufficient-evidence explanation     ]
[ Source 1 · date ] [ Source 2 · date ]
[ Inspect source ] [ Download report if available ]
```

## Domain screens

| Screen | Primary content | Guardrail |
| --- | --- | --- |
| Water | Observed extent, comparison, date and coverage | Exploratory water classification; unknown separate |
| Flood | Baseline/event map and candidate transitions | Potential inundation only, no forecast |
| Heat | Surface-temperature map, vegetation overlay | Surface temperature, relative hotspots |
| Atmosphere | Regional aerosol cells and comparison support | AOT is not surface PM or AQI |
| Roads | Photo locations, image review and history | Human-marked candidates and attribution |
| Nutrition | Institution, declared menu, food-only evidence | No automatic food recognition |
| Sanitation | Authorized image search/upload and review | Visible candidates only; no inferred priority |
| Education | Facility list, privacy approval, evidence review | No people in photos; role-separated approval |
| Development | Project/site, two dates, change candidates | Spectral change does not prove completion |
| AI Intelligence | Question, cited answer, evidence and report | Abstain when evidence is insufficient |

Each screen includes loading, empty, permission denied, unavailable data and retryable failure states. Keep the location and date visible during recovery.
