# CivicLens product design

## Direction

A light civic atlas with navy navigation, teal actions and generous map space. Lead with the selected place and the question a person can answer. Use observations and dates from authorized APIs only. Keep the domain URLs and OIDC callback intact.

## Navigation

- **Explore** at / opens the map-first overview and current location.
- **Investigate** links to Water, Flood, Heat, Atmosphere, Roads, Nutrition, Sanitation, Education and Development. Keep direct links and active states.
- **Ask CivicLens** opens /intelligence for evidence-grounded questions.
- Account exposes sign-in or sign-out. Do not show inactive notification controls. Display the current page in the breadcrumb.

Desktop uses a compact left rail and a wide map with a contextual side panel. On narrow screens use a labeled navigation drawer and stack the map above the task panel. Retain visible focus and a skip link.

## Location

Use the existing authorized area lists where exposed by domain clients. Offer Select saved area and Draw area on map. Explain vertex placement, undo, clear, name and save; validate before submitting. Keep selection scoped to the current authorized user. Store only server-returned area IDs. On route change retain the selection in session state only when still authorized. Never expose another user's areas.

Place search is a future capability until a licensed geocoder is configured. For this release offer saved areas and map navigation. A coordinate entry alternative supports keyboard use. MapLibre currently has a background style without a basemap. A configured, licensed tile style with attribution is optional. If absent, label the map as a blank coordinate canvas and offer non-map selection.

## Guided flow

Select location → choose available observation or dates → start analysis → view progress → understand results → inspect evidence → download available report.

Show fixed datasets as fixed, and state when no observations are available. Existing domain endpoints govern allowed inputs. Do not promise arbitrary date coverage, automatic source selection, cancellation or report generation where the domain does not support them.

## Scientific language

Use “Reviewed finding” only for a stored human review. “Exploratory result” describes unvalidated analytical output. “Suggested for review” is an unconfirmed model suggestion. “Not enough data” replaces numeric claims when coverage is insufficient. Preserve units, dates, coverage and source limitations near each result. Never imply forecasts or personal health exposure.

See [screen specifications](screen-specifications.md) for wireframes and [component contracts](component-contracts.md) for integration boundaries.

## Capability decisions

| Capability | Observed implementation | Release decision |
| --- | --- | --- |
| Saved areas | Domain endpoints such as /api/v1/intelligence/areas and /api/v1/water/areas return authorized areas | Reuse an authorized list adapter; the core /areas controller currently exposes creation only |
| Area creation | POST /api/v1/areas validates bounded WGS84 polygons and requires analyst or admin | Show permission guidance for other roles |
| Map | MapLibre is installed; the overview has a background-only style, while Roads and Sanitation reference public OpenStreetMap tiles | Review tile usage policy, attribution and privacy before enabling a shared basemap; retain a no-tiles mode |
| Place search | No geocoding client or endpoint found in the inspected frontend and backend | Defer external search; use saved areas or coordinate navigation |
| Reports | Intelligence provides an authorized text report; artifact endpoints provide authorized downloads | Offer these where available; a universal formatted report requires new backend work |
| Progress | Job client reads status and supports cancellation | Reuse existing job contract where the workflow exposes a job ID |
