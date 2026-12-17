# UX audit

Scope is the merged React application at 3f55730. Findings below are from source inspection. Browser inspection was attempted on the local application, but the browser control was unavailable while Chrome was in use. Visual and interaction checks remain part of acceptance.

## Shared issues

- The dark shell uses small uppercase labels, a long domain list and a static Overview breadcrumb. Development and decorative account/notification controls compete with the main task.
- Overview shows placeholder metrics and a map with only a background style. No place search is exposed. The map cannot explain geography without a basemap.
- Drawing requires clicking vertices and saving an AOI. There is little help correcting a shape or choosing an existing area.
- Forms and results are separated by domain with different terminology. Job identifiers, processor states, technical units and raw diagnostics appear before the answer.
- Protected data depends on sign-in and role. Empty, unavailable, failed and insufficient observations can look alike. Some actions are disabled without explaining the prerequisite.
- The shell uses same-origin API calls and centralized OIDC callback with PKCE. Preserve these flows and server-side authorization.

## Domain review

| Route | Observed friction | Proposed response |
| --- | --- | --- |
| /water | NDWI and cloud controls appear beside basic dates | Date presets and advanced sensitivity disclosure |
| /flood | Fixed historical scenes and technical filter names | Describe the fixed event and potential change |
| /heat | Cached run and thermal grid language | Explain surface temperature and available dates |
| /atmosphere | AOT product and comparison dates need interpretation | Explain regional aerosol observations and missing coverage |
| /roads | Source, bounding boxes and review status are technical | Photo-led review with explicit manual confirmation |
| /nutrition | Institution, authorization, menu and upload form is dense | Stepwise meal submission and human review |
| /sanitation | Coordinates, source and rights fields interrupt review | Area-first submission and photo review |
| /education | Facility registration and privacy approval have distinct permissions | Separate facility, upload and independent approval steps |
| /development | Project, site, milestone and comparison controls share space | Project context first, then comparison and review |
| /intelligence | Evidence queries and downloads require understanding sources | Question box, cited answer and visible limits |

These are design findings, not results from a user study. Existing scientific and permission constraints remain authoritative.
