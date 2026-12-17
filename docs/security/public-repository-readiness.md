# Public repository readiness

A scan of 825 historical Git blobs found no matches for private keys, AWS or
GitHub tokens, JWTs or credential URLs. A credential assignment match in
.env.example was inspected across its revisions and contained placeholders.
No tracked .env, .netrc, private key or model weights were found. This pattern
scan cannot detect every secret or personal detail.

Local environment files, model caches, generated rasters and image outputs
are ignored. Review attribution and redistribution rights for manifests and
screenshots before publication. Atmospheric source redistribution rights
remain unresolved. Keep source imagery local. Rotate any credentials previously
shared outside the local environment. No history was rewritten.

Publication remains on hold for security findings and release review.

Before release, revoke previously shared provider credentials at their issuers, update ignored local values, invalidate old sessions and verify replacements. Create a fresh local environment from the placeholder example and bootstrap unique secrets. Never ship development accounts, volumes, source imagery or model caches. The 027B ignore rules also cover uploads and private-uploads directories.
