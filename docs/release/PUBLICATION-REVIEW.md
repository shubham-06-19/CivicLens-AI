# Publication review · CL-D06-029A-02

Status: **source package prepared for local evaluation; public publication held**.

The tracked tree was inspected for environment files, sensitive-data/model/archive extensions, large binaries, configured secret values, private-key/JWT patterns and owner-specific paths. At the start of this review there were 664 tracked files, no file over 2 MiB, no configured-secret/private-key/JWT matches, and only `.env.example` and `frontend/.env.example` environment templates. Neither real imagery, model weights, database files nor private uploads were tracked. This is a bounded scan, not a guarantee that all secrets or personal data have been detected.

Two retained screenshots, `docs/ux/screenshots/explore-desktop.png` and `heat-mobile.png`, were visually inspected. They contain empty-state CivicLens UI, no names/account details, credentials, populated civic records, source photographs or third-party basemap tiles. They may be referenced by the README with their limitations; no additional screenshots were captured or included.

Historical evidence in CL-D02-008, CL-D02-009, CL-D02-011 and processor CL-D02-007 contained owner-specific home/worktree paths. Current documentation replaces those prefixes with explicit placeholders while retaining the historical command outcome. Local temporary paths are historical context, not release dependencies. Git history is not rewritten; its older path values remain in the separate history and require review before publication.

## Owner decisions and unresolved requirements

1. **Project license:** no root LICENSE exists. Choose and authorize a code license before making redistribution/open-source claims. No license was silently applied.
2. **Credential rotation:** rotate/revoke provider credentials previously shared outside the repository, particularly Bhoonidhi credentials, and any other disclosed tokens. Verify Mapillary/Earthdata/local secrets as applicable. A clean current-tree scan does not invalidate previously exposed credentials. Rotation was not performed in this task.
3. **History and notices:** preserve the Git history separately, but do not publish its bundle without a full historical secret/privacy and third-party notice review. Current-tree checks do not certify every historical revision.
4. **Security:** public hosting remains unsupported. The restricted visual overlay is excluded. Existing OS-image coverage and dependency advisory limitations remain as documented in the security disposition.
5. **Installation:** CL-D06-029B must run independent clean-install acceptance. Cached-image checks on a populated isolated stack are not that acceptance.

Source archives include committed source/documentation only, with a source-commit sidecar and checksum. Local `.env`, uploads, databases, datasets, downloaded models, build artifacts and unrelated `work/` remain outside them. No GitHub repository, release or website was published.
