# Real-observation demonstration

The loader creates a clearly labeled Nutrition institution and Education facility using three licensed public photographs. It demonstrates real processing, review, evidence, authorization and deterministic answers. It does **not** establish actual meal provision, school compliance or local conditions.

## Run

Start the existing local application and use its generated `.env`. Python 3.9+ with the standard library is sufficient. No optional inference model is required. From the repository root:

```sh
scripts/release/load-demo.sh --env-file .env --download-inputs
```

For a separately configured local installation:

```sh
scripts/release/load-demo.sh \
  --app-url http://localhost:15174 \
  --issuer http://localhost:18181/realms/civiclens \
  --env-file /path/to/isolated-install/.env \
  --state outputs/demo-isolated/state.json \
  --input-root outputs/demo-isolated/inputs \
  --download-inputs
```

The standard application URL is `http://localhost:5173`; the issuer defaults to `OIDC_ISSUER_URI` in the environment file or the standard local realm. URLs are restricted to HTTP loopback: this is a local development demonstration, not a production administrative client. Credentials are read, never printed or sent as command-line values. `PYTHON` can select an existing Python interpreter. `--only nutrition` allows a bounded first stage; omit it to resume and complete Education and questions.

The environment must contain the existing `DEV_ANALYST_USERNAME`, `DEV_ANALYST_PASSWORD`, `DEV_VIEWER_USERNAME`, `DEV_VIEWER_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD`, and optionally `KEYCLOAK_ADMIN_USERNAME`. The loader uses the already configured local `civiclens-e2e` authentication client and Keycloak admin API. It does not change browser OIDC/PKCE configuration or the ordinary viewer's roles.

## What is created

- One demonstration AOI registration, institution and facility. The AOI is illustrative, not verified photograph geolocation.
- Three Nutrition observations from two public food photos; the third intentionally repeats the first to demonstrate exact duplicate detection.
- An illustrative declared menu (Rice, Paratha, Dal) and service date of 2025-03-12. Neither is claimed as observed fact.
- A separate generated reviewer account, with scoped institution/facility grants. Each meal review explicitly defers conclusions and menu comparison.
- One previously visually inspected, checksum-pinned, people-free classroom photograph. The separate reviewer approves privacy and records an uncertain inspection with no defect candidates.
- A deterministic “Summarize nutrition and education” answer with authorized citations and a downloadable report. “Predict flood risk” must abstain.

The automated reviews are labeled **SCRIPTED DEMONSTRATION REVIEW**. They demonstrate the human-review persistence path; they are not fresh independent human assessments. The classroom timestamp uses a documented UTC encoding assumption because the original capture clock has no timezone. Food recognition remains `HUMAN_REVIEW_REQUIRED`; optional embedding/model absence is not hidden as successful inference.

## Resume and inspect

Repeat the same command with the same state path. State is stored atomically with mode 0600 under ignored `outputs/`; concurrent execution is locked. The loader validates saved resources against authenticated server records, reuses submission idempotency keys, checks existing reviews and compares completed record counts. Unique run labels recover institution/facility/AOI creation after a lost response; photo uploads are recovered by checksum. Ambiguous interrupted creation stops for inspection rather than creating another record.

Do not delete state to work around an error. After a database reset, saved identifiers are rejected. Use a new state only after confirming the installation is genuinely fresh. Restoring an interrupted run requires its state and the same local credentials; rotating the admin password changes the generated demo-reviewer password and requires owner-managed identity recovery. After successful loading, read the separate reviewer login privately from `outputs/demo/state.reviewer.env` (or the corresponding `.reviewer.env` beside your custom state). It is mode 0600 and ignored by Git. Do not paste it into reports. The dedicated reviewer remains in this local realm; the ordinary viewer remains unprivileged.

Sign in as the existing analyst at the configured application URL. Open Nutrition and Education, select the **DEMONSTRATION ONLY** records, inspect observations and the explicitly inconclusive reviews. Open Ask CivicLens to inspect the saved supported answer and citations. Download its report. Every loader run verifies artifact sizes/SHA-256 and checks that the ordinary viewer cannot retrieve the observations, findings, evidence, artifacts or report.

## Validation and scope

CL-D06-029A-01-R1 completed four real processing jobs and repeat-run verification in the existing isolated stack. See [execution evidence](../../evidence/CL-D06-029A.md) for actual IDs and counts, and [demo inputs](DEMO-DATA.md) for licenses and exact-image acquisition. Full application regression, other domain loading, optional model inference and release archive generation are outside this task.
