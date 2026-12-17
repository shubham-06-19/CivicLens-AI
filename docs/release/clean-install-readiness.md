# CL-D06-029 packaging handoff

## Verified boundary

A tracked-file export of fa4ea6a started under a unique Compose project with fresh volumes and bootstrap-generated credentials. Images were already cached. Alternate loopback ports 18180 and 15173 and a matching diagnostic harness kept the existing deployment untouched. The fresh diagnostic passed. The cached frontend bundle uses its normal compiled issuer, so this alternate-port test covered CLI authentication and the same-origin diagnostic API only. Full browser PKCE was tested separately on normal ports. No clean-machine pull, source rebuild without caches or empty-state browser walkthrough is claimed.

## Evaluator path

1. Provide Docker Compose with amd64 emulation for PostGIS on ARM64, a trusted workstation, network for initial builds, free ports 5173 and 8180 and sufficient disk. The tested Docker allocation was 10 CPUs and 7.75 GiB. This is a measured setup, not a minimum.
2. From a clean checkout run `scripts/setup/bootstrap-local.sh`, then `docker compose up -d --build --wait` and `docker compose ps`. Bootstrap creates the ignored .env with unique passwords and signing secrets and an empty Roads directory. Never copy an owner's environment, identity database, artifacts, work directory or volumes.
3. Open http://localhost:5173 and use the generated DEV_ANALYST_USERNAME and DEV_ANALYST_PASSWORD locally. Keycloak uses localhost:8180. With Python 3 run `python3 scripts/testing/e2e-diagnostic.py` for a non-scientific smoke check. Stop with `docker compose down` and preserve volumes.
4. Expect no saved civic observations on an empty database. Create an area. Evidence, comparisons and cited answers need authorized records. Empty caches cannot produce satellite or street observations. Supply explicit unavailable-data guidance. No paid API is required.

## Inputs for a reproducible demonstration

- Start with the CC0 classroom file referenced in `experiments/education/source-manifest.json`. Verify checksum, facility authorization and independent privacy review. Use the two CC BY-SA 4.0 Commons examples in `experiments/nutrition/source-manifest.json` with attribution, licence and declared-menu context. Keep demonstration institutions and review actions clearly labeled as examples.
- For Roads use `experiments/vision/output/roads/acquisition-manifest.json` and matching images under `images/`, or a local Mapillary token for authorized live access. Preserve capture dates, contributor attribution and licence. Sanitation can use an authorized people-free upload. Check redistribution permissions before packaging any imagery.
- Heat requires `experiments/satellite/output/heat/rasters/` with surface-temperature-k.tif, surface-temperature-uncertainty-k.tif, qa-pixel.tif and metadata.json, and sibling vegetation/ with red.tif, nir.tif, scl.tif and metadata.json. Use the verified Landsat and Sentinel pair.
- Flood requires `experiments/satellite/output/flood/rasters/` with replacement-20240522 and event prefixes for hh, hv, lia and quality-mask TIFFs, replacement-20240522-metadata.json and metadata.json. Original acquisition needs authorized Bhoonidhi access. Do not bundle restricted EOS-04 data.
- Water and Development require suitable Sentinel-2 coverage from Earth Search. Atmosphere requires covered S5P-PAL observations. Keep atmospheric products local. Live availability and provider quotas are external. The benchmark reused stored records for these domains.
- Base Compose supports deterministic answers, image quality checks, duplicate checks and supervised reviews. No weights required. Follow [model setup](../deployment/intelligence-models.md) only for optional Qwen. Keep the visual overlay outside the default release. Offline use requires existing local inputs, images and services. Do not advertise live acquisition offline.

## Packaging gates

Prepare a source-only archive, checksum list, attribution sheet and separate download instructions for permitted examples. Verify from an empty machine on standard ports, including fresh sign-in, empty states and one authorized photo review. The original batch scripts assume embeddings and previously saved IDs. Do not present them as a fresh default demo. Rotate previously shared credentials and review tracked screenshots before publication. Public hosting remains unsupported.
