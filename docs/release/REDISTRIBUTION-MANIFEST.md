# Redistribution inventory

Reviewed 2026-12-20. Status describes the evidence available for this release,
not a legal opinion. The owner approved publication of authored source and
accepted applicable obligations for cleared material. Unresolved media remains excluded.

| Material | Disposition | Conditions |
| --- | --- | --- |
| CivicLens source | PASSED | Apache-2.0 approved for authored CivicLens source only. It does not relicense third-party works. [Apache license](https://www.apache.org/licenses/LICENSE-2.0). |
| Copernicus Sentinel | OWNER_ACTION_REQUIRED | Use the [Copernicus legal notice](https://ewds.climate.copernicus.eu/licences/ec-sentinel) for each published adaptation, including the observation year. Retain source identifiers and attribution. Do not bundle raw local imagery. |
| USGS Landsat | PASSED | [USGS citation guidance](https://www.usgs.gov/centers/eros/data-citation/) supports crediting USGS for federally created products. Preserve scene provenance and credit. Check any separately sourced elements. |
| ISRO/NRSC EOS-04 | REMEDIATION_REQUIRED | [Bhoonidhi terms](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/TnC.html) distinguish data access and licensing. Free access is not a blanket redistribution grant. No raw products or source maps in public media; retain only reviewed aggregates pending written permission. |
| Atmospheric observations | REMEDIATION_REQUIRED | Redistribution terms remain unresolved. Keep source files and maps local; review aggregate disclosures and obtain product-specific permission before release. |
| Mapillary | OWNER_ACTION_REQUIRED | [Provider terms](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data) identify CC BY-SA. The video uses two attributed cropped images; preserve author, source link, license and share-alike for adaptations. Do not bundle raw photographs. Review visible plates/faces and attribution at full resolution. |
| Wikimedia Commons | OWNER_ACTION_REQUIRED | [Demo data inventory](DEMO-DATA.md) records two CC BY-SA 4.0 food photos and one CC0 classroom. Preserve author, source, license and changes for adaptations. Downloads occur at runtime, not in images. |
| DINOv2 | PASSED | [Model card](https://huggingface.co/facebook/dinov2-small) declares Apache-2.0. Weights are not bundled. Preserve upstream notices if separately distributed. |
| OWL-ViT | PASSED | [Model card](https://huggingface.co/google/owlvit-base-patch32) declares Apache-2.0. Optional visual overlay is excluded from the default image. |
| Qwen | PASSED | [Model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) declares Apache-2.0. Optional weights are not in the five release images. Verify any quantized redistribution separately. |
| Application dependencies | OWNER_ACTION_REQUIRED | Maven, Python and npm dependencies retain their own terms. The frontend image exposes collected npm LICENSE/NOTICE texts, including build-time packages. Review missing notices and preserve JAR and Python license metadata. See [runtime inventory](../security/runtime-dependency-inventory.md). |
| Base images | OWNER_ACTION_REQUIRED | PostGIS, Keycloak, Temurin, Maven, Python, Node and nginx retain upstream terms and OS notices. Review applicable source-offer and notice obligations for the exact platform images. Published custom image digests are in the release image manifest. |
| Presentation | OWNER_ACTION_REQUIRED | Optional presentation assets are excluded from public history. The private source record documents attribution and review. Obtain permission before distributing any slides. |
| Sarvam narration | OWNER_ACTION_REQUIRED | Optional video and narration assets are excluded from public history. The owner must confirm Sarvam terms before distribution. No voice generation was performed here. |

Keep credentials, source caches, owner uploads, private records, database
volumes, model weights and raw restricted imagery out of source and images.
The current review is bounded and does not establish complete legal clearance.

## Final media clearance, 2026-12-20

The owner confirmed permission and applicable obligations for the exact presentation PDF and synchronized Sarvam-narrated video. These two assets are now cleared for this release. See [attribution](FINAL-MEDIA-ATTRIBUTION.md). Earlier pending-media statements describe the prior review state. Raw products and private source media remain excluded.
