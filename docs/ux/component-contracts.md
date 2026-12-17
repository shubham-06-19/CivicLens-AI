# Proposed component contracts

These are frontend interfaces for implementation. Adapt existing API responses at the feature boundary; do not change server schemas.

| Component | Inputs and events | Behavior |
| --- | --- | --- |
| LocationPicker | authorized areas, selected ID, loading/error, onSelect, onCreate | Select a saved area or open drawing; refresh after save |
| AreaDraw | geometry, onChange, onSave, onCancel | MapLibre polygon with undo, clear and keyboard coordinate alternative |
| DateChoice | supported dates or range, value, onChange, fixed flag | Validate order; never imply a date is available without evidence |
| AnalysisGuide | area, domain inputs, canSubmit, onSubmit | Validate required fields, explain disabled action, preserve safe edits |
| JobProgress | job state, progress, onCancel when supported | Poll existing job endpoint; stop on terminal state or unmount |
| FindingSummary | finding, units, date, coverage, limitations | Render missing values explicitly; show provenance |
| EvidenceDrawer | authorized evidence IDs, onClose | Fetch through existing authenticated clients; restore focus |
| CompareView | dated observations, common coverage, values | Distinguish unknown from zero and disclose unequal support |
| PhotoInput | file, rights confirmation, privacy state, onSubmit | Validate size/type locally and on server; no people or unauthorized imagery |
| ReviewPanel | candidate, review history, permitted actions, onSave | Suggestions require explicit human action; preserve independent approvals |
| ReportAction | authorized report capability, onDownload | Fetch existing report or artifact; explain unavailability |
| CitationAnswer | answer, citations, limits, onOpenSource | Cite stored findings, show abstention and preserve source authorization |

## Boundary rules

- Pass IDs and typed values, never credentials in URLs or logs. Existing clients attach bearer tokens.
- UI role hints are supplementary. The server remains authoritative for every read, write and download.
- Keep selection state separate from form drafts. Clear protected state on sign-out or authorization failure.
- Render loading, empty, unavailable, denied and failed states separately. Retry only safe reads automatically. Reuse the same idempotency key for a retried submission.
- No new geocoder, tile endpoint or report format is implied by these components. Keep capability detection at the adapter boundary.
