# Troubleshooting

| Symptom | Safe next action |
| --- | --- |
| Docker unavailable | Start Docker Desktop and grant this terminal access. No software is installed by setup. |
| Port in use | Use a distinct project name and custom ports per INSTALLATION. Setup permits ports belonging to its own running project. Do not stop the owner's app. |
| PostGIS fails on ARM64 | Enable AMD64 emulation; retain the specified image/platform. Do not substitute plain PostgreSQL. |
| Build/pull fails | Check network and free disk, inspect the failed service build, then rerun start. Avoid broad dependency upgrades. |
| Health timeout | Run `docker compose ps` and inspect the failed service's logs locally. Never share full environment or token-bearing logs. |
| Invalid redirect URI / wrong issuer | Use the same port variables for setup/start/loader/verify. Rebuild the frontend after changing ports. Keep explicit callback origins and PKCE. |
| Login fails after container removal | Keycloak's local development identity state was in that container. Preserve it with stop/start; reconcile identities with the owner rather than deleting database records. |
| Download checksum mismatch | Stop. Source may have changed. Do not weaken the hash check or substitute another image. Use the exact approved source or report the unavailable input. |
| Stale demo state | Confirm the database/reset history and installation URL. Do not delete state to hide an error. Only a genuinely new installation should use a new state file. |
| Interrupted resource creation | Loader recovers unique run labels and submission keys; ambiguous cases stop for server inspection instead of duplicating records. |
| Reviewer login after admin-password rotation | Owner must reconcile the dedicated local reviewer identity. Do not grant the ordinary viewer reviewer privileges. |
| Similarity/model unavailable | Expected in base mode. Quality/hash checks and human reviews remain; do not report unavailable embeddings as successful classification. |
| Empty environmental dashboard | No satellite datasets are bundled. Provide authorized inputs per INSTALLATION. Empty is not a measured zero. |
| Map has no street tiles | Coordinate canvas works without a paid basemap; no geocoding/basemap service is promised. |
| Unsupported answer | Inspect authorized evidence, date/coverage and limitations. Abstention is expected for unsupported claims. |

Shutdown: `./scripts/release/stop.sh`. This retains containers, identities, database and artifacts. No release command removes volumes. Diagnostic verification creates one clearly labeled job/area each time. Keep unrelated production or owner stacks out of the selected Compose project.
