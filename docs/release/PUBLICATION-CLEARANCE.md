# CivicLens publication clearance

Reviewed 2026-12-19. **Publication is on hold.** No GitHub or Docker Hub
publication was performed. Intended Docker Hub namespace is `pikachu98`;
that designation does not authorize a push.

| Requirement | Status | Evidence and action |
| --- | --- | --- |
| Project license | OWNER_ACTION_REQUIRED | Apache-2.0 is proposed. The full [draft text](Apache-2.0-LICENSE-DRAFT.txt) is not a grant. Confirm rights ownership, employer clearance and final license choice. Then install the approved text as root `LICENSE` and identify the authorized copyright holder in `NOTICE`. |
| Third-party notices | REMEDIATION_REQUIRED | [Redistribution inventory](REDISTRIBUTION-MANIFEST.md) records scope. Frontend images now include collected npm notices. Check missing upstream notices and all shipped binary/container terms before publication. |
| Active local credentials | PASSED | The `civiclens-release` database password, Keycloak administrator, analyst/viewer passwords, processor credentials and signing keys were rotated together. Old account passwords were rejected; PKCE login, health and a new diagnostic job passed. No records or volumes were deleted. |
| Other local installations | OWNER_ACTION_REQUIRED | Stopped legacy and test projects/volumes were not rotated. Retire or coordinate rotation of any retained credentials before reusing them. The old root `.env` was preserved. |
| Provider credentials | OWNER_ACTION_REQUIRED | Bhoonidhi credentials were disclosed in prior conversation. Revoke/rotate at the provider and update ignored local configuration. Revoke/rotate any Mapillary or other provider tokens previously shared. Local absence does not revoke an account. |
| Git history | REMEDIATION_REQUIRED | All reachable local branches were scanned. A legacy Keycloak client secret occurs in historical blobs and the previous HEAD. It was removed from the current realm source. Historical owner-specific paths also remain. Do not publish existing history or bundles. Obtain explicit owner approval for a history remediation strategy; no history was rewritten. |
| Source archive | REMEDIATION_REQUIRED | The independently tested archive at `b4e7815f7ae818f111a99a8538ec5d6c69905036` contains the legacy client secret. Quarantine it and the history bundle. Rebuild and independently accept a sanitized release after history decisions. |
| Docker images | OWNER_ACTION_REQUIRED | Five custom images exist locally for ARM64 and AMD64. Only frontend images were rebuilt for npm notices. No registry push or registry digest verification occurred. Pin published digests only after approval. |
| Upstream PostGIS key | OWNER_ACTION_REQUIRED | The upstream approved image contains an OS default Snakeoil TLS key. Local PostGIS does not use it for TLS and is private. It is not an application credential. Retain upstream image provenance; review again if deployment or TLS configuration changes. |
| Media and data | OWNER_ACTION_REQUIRED | See the redistribution inventory. Owner must approve public distribution of media, attribution and share-alike compliance. Raw restricted imagery, model caches, private records and volumes stay local. |
| Competition package | REMEDIATION_REQUIRED | `AGENTS.md`, tests, commit history, evidence sources and local runnable release exist. Public repository and runnable public release URL are pending. The old archive cannot be published. Evidence Pack PDF is 18,995 bytes, below 10 MB. |
| Publication | NOT_APPLICABLE | This task expressly excludes publishing. Complete the gates above before separately authorizing any push. |

## Review scope

`git rev-list --objects --all` covered 1,036 reachable blobs across 29 local
refs and no tags. The bounded scan checked key/token patterns, configured
local values, legacy client secrets, email and owner-path patterns; a second
pass reviewed literal credential assignments. Two historical legacy-secret
blobs and four historical owner-path blobs were found. Example placeholders,
test-only synthetic values and public attribution identifiers are not live
credentials. The current realm secret was removed, but existing commits still
contain it. No matching GitHub/AWS-style tokens, JWTs or private-key headers
were found by that scan. This does not prove absence of all sensitive content.

The presentation PDF and video were sampled visually, the PowerPoint embedded
media were checked for EXIF and local-path markers, and provenance was
reviewed. Full-resolution privacy and rights approval remain with the owner.
Git commit author metadata includes two distinct email identities and needs
owner review before public history is shared. Source ownership and confidential
employer content cannot be established by automated scanning.

## Owner actions

1. Confirm source ownership, employer clearance, Apache-2.0 selection and
   redistribution permissions. Approve the copyright attribution.
2. Revoke exposed provider credentials at their issuers. Coordinate any
   retained legacy installation credentials with their actual databases and
   identity stores; do not delete volumes or reset databases.
3. Approve a history remediation strategy. Scan the resulting history, all
   intended refs and archive again. Do not publish the existing bundle.
4. Rebuild the release archive, repeat independent acceptance and review
   dependency/media notices. Authorize registry publication separately.
5. Verify public judge access and actual image pulls after authorized release.

See [task evidence](../../evidence/CL-D06-033A.md).
