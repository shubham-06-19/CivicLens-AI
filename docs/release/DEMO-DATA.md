# Approved demonstration inputs

No image binaries are committed or bundled. A fresh evaluator can run `scripts/release/load-demo.sh --download-inputs`. The loader downloads only the three approved files from Wikimedia Commons, verifies SHA-256 **before saving or submitting**, and preserves author/source/license attribution in the application. Fresh downloads were executed successfully on 2026-12-18; all three matched the hashes below. A future source change or outage fails closed, never substitutes imagery.

| Local input (under `--input-root`) | Source and author | License | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| `nutrition/INDIAN_FOOD.jpg` | [INDIAN FOOD](https://commons.wikimedia.org/wiki/File:INDIAN_FOOD.jpg), Anushtha Raghuwanshi | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 1117217 | `659c7f0ce7cc7a3d52465cbf99913be79ecbca3e52881d0e12b2a0fa23bdab20` |
| `nutrition/Indian_homemade_thali.jpg` | [Indian homemade thali](https://commons.wikimedia.org/wiki/File:Indian_homemade_thali.jpg), Radhika41 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 253076 | `52a74470400721618580d1aa5f0827943f6dc7a62524bbb9c21c04971dad47bd` |
| `education/empty-classroom.jpg` | [Empty class room](https://commons.wikimedia.org/wiki/File:Empty_class_room.jpg), Saral Shots | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 144950 | `a6e26928a896f8f2b888108485d0d7a55c8d3cdd90746102bb5a2b20fd96b337` |

Source manifests: [Nutrition](../../experiments/nutrition/source-manifest.json), [Education](../../experiments/education/source-manifest.json). Nutrition downloads use the original Commons upload paths; Education uses Commons `Special:FilePath/Empty_class_room.jpg?width=960`. The classroom is the provider's resized 960×720 version; the food images are unchanged originals. Preserve attribution and applicable share-alike terms for derivatives. These image licenses do not select a license for CivicLens code.

For offline loading, copy the exact verified files into the paths above and omit `--download-inputs`. Defaults are under ignored `outputs/demo/inputs/`. The classroom source clock is 2019-01-18 08:38:55 without a timezone; UTC is only a storage assumption. Neither source proves the registered demonstration AOI or facility location. The meal date/menu are explicitly illustrative context.

The loader does not download Mapillary, satellite, GFM, Bhoonidhi or atmospheric data. Their provider restrictions and existing local-data limitations remain unchanged. Do not bundle owner caches or source imagery into the release archive.
