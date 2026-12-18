# Model and reasoning discipline

## Evidence classes

The committed [development ledger](../../evidence/model-usage.csv) records model names for some tasks and generic Codex labels for others. A recorded name is evidence of the ledger entry. It does not independently establish reasoning effort or a model revision.

The owner reports GPT-6 Medium for much implementation and High for selected architecture, UX and security tasks. This is an owner report supplied for this pack. No per-task session settings were supplied to substantiate those assignments. No individual task is marked Medium or High as verified.

The [structured review](development-model-review.csv) lists the committed OpenAI entries and their evidence references. Complexity is a retrospective assessment of the work. Rationale is documented only when a source explicitly gives it. Otherwise the review describes task fit as a retrospective interpretation. It is not a contemporaneous model-selection record.

## Examples

| Task | Recorded model | Effort | Outcome and fit |
| --- | --- | --- | --- |
| CL-D03-012 | Codex GPT-6 | Unavailable | Nutrition review implementation. Bounded UI and persistence work. |
| CL-D04-023 | Codex GPT-6 | Unavailable | Integrated visual, language and geospatial enhancements. Cross-service validation justified focused runtime checks. |
| CL-D04-024 | Codex | Unavailable | UX design and ownership plan. Design review preceded parallel implementation. |
| CL-D05-027B and 027C | gpt-6.3-astra | Unavailable | Security remediation and bounded release closure. Narrow retests checked fixes. |
| CL-D05-028 | gpt-6.3-astra | Unavailable | Performance and acceptance. Measurements used a documented local configuration. |

These names follow the committed ledger. No exact provider revision is established by these entries. The working-tree ledger has additional uncommitted changes. It was inspected and preserved, and its new rows are excluded from the structured review until the owner resolves provenance.

## Usage boundaries

The records show focused continuations for failed tests, reuse of cached real observations, separate worktrees, and a freeze before packaging. These choices limited repeated work. Actual token consumption, monetary cost and session duration are unavailable. No claim of a measured saving is made.

For future work, record the model and effort displayed in the session at execution time, the task ID and the observed result. A recommended setting is a proposal and requires separate execution evidence.

## Model-selection summary

| Task type | Recorded configuration | Recommended effort and rationale |
| --- | --- | --- |
| Focused test correction | Codex; exact effort unavailable for CL-D01-003D | Medium for a bounded assertion change after reproduction |
| Architecture and contracts | No verified per-task effort for CL-D01-005A/B/C | High for interacting interfaces and ownership decisions |
| Integrated implementation | Codex GPT-6 recorded for CL-D04-023; effort unavailable | Medium for scoped implementation with focused checks |
| UX and security | Codex recorded for CL-D04-024; gpt-6.3-astra recorded for CL-D05-027B; effort unavailable | High for ambiguous journeys, trust boundaries and risk review |
| Release continuation | Exact model disputed or unavailable for CL-D06-029A-02 | Medium for bounded packaging corrections and verification |

The right column is a retrospective recommendation. The owner's broad Medium/High report is not proof of the setting for any row. Model names follow the committed ledger and supporting records; neither is a complete session configuration export.
