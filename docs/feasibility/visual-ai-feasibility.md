# CPU-compatible visual AI feasibility decision

**Task:** CL-D01-004A
**Status:** Feasibility PoC completed; no civic-domain classification validated and no production detector implemented.

## Decision

Use **DINOv2-S/14** as a CPU feature backbone candidate, with separately validated task heads. Use **MobileNetV3-Small** only after training on authorized data or clearing upstream weight rights. Use **64-bit pHash plus SHA-256** for duplicate triage. The bounded DINOv2 CPU embedding, similarity, and offline loading checks are VERIFIED; duplicate triage is VERIFIED_WITH_LIMITATIONS. Road/food classification is DOMAIN_CLASSIFICATION_NOT_VALIDATED; production classifiers and localized detectors are PRODUCTION_DETECTORS_NOT_IMPLEMENTED.

This is an architecture decision, not evidence that any target category works. Road damage, Indian meal categories, garbage, facility defects, and construction change all need representative, permissioned, labeled evaluation. DINOv2 is not an object detector or text-image zero-shot model by itself; box masks/classification require trained task heads. Construction progress should be expressed as evidence-supported visual change, not a completion percentage without a validated method.

## Bounded shortlist

Sizes below are official checkpoint or parameter figures where available; runtime RAM ranges are engineering estimates for single-image CPU inference, not measurements from this project. Actual latency/RSS must be measured on the target ARM64 deployment image.

| Approach and actual identifier | License and commercial/redistribution position | CPU, size, offline and Python | Tasks and CivicLens limitations |
|---|---|---|---|
| **Primary shared encoder: Meta DINOv2 ViT-S/14**, `facebook/dinov2-small` (21M parameters) | Official repo/model card states code and weights Apache-2.0. Commercial use and redistribution are generally allowed under Apache notices, attribution, patent and change-notice terms. Check third-party assets/data and preserve the license/notice. | PyTorch/Transformers CPU path; 88.2 MB safetensors checkpoint. Estimated roughly 0.5–1.5 GB peak RSS for 224px batch-1 embedding, implementation-dependent and unmeasured. Fully offline after checkpoint and processor files are cached. | Global/patch embeddings, nearest-neighbor similarity/retrieval; linear or k-NN classifiers and downstream segmentation/detection heads. No text encoder or native zero-shot; no pretrained pothole, Indian meal, garbage, or defect class guarantee. Strong shared representation, but each localized detector/segmentation head still needs labels and validation. |
| **Object-detection baseline: Torchvision `fasterrcnn_mobilenet_v3_large_320_fpn`, `FasterRCNN_MobileNet_V3_Large_320_FPN_Weights.COCO_V1`** | Torchvision code is BSD-3-Clause. Torchvision warns that pretrained weights may have separate terms derived from training data; its code license alone is not a blanket model-weight grant. The COCO checkpoint's exact redistribution/commercial scope needs review before product use. | PyTorch CPU compatible; 19.4M parameters, 74.2 MB checkpoint, 0.72 GFLOPs at the documented configuration. Estimated ~0.5–1.5 GB single-image process RSS; unmeasured. Local/offline after download. Python API is directly documented. | Provides bounding boxes for COCO classes and is a practical detector implementation baseline. COCO labels do not include potholes, road cracks, generic garbage, Indian meal components, or structural defect taxonomy. Transfer learning is necessary; low 320 input resolution may miss small defects. |
| **Lightweight fallback classifier: Torchvision `mobilenet_v3_small`, `MobileNet_V3_Small_Weights.IMAGENET1K_V1`** | Torchvision implementation is BSD-3-Clause. The project explicitly cautions that pretrained model weights may have their own terms; ImageNet lineage is not automatically covered by the code license. Treat the checkpoint as conditional pending per-weight/data rights review. Code/architecture may be used to train from scratch on licensed project data. | 2.54M parameters, 9.8 MB official checkpoint, 0.06 GFLOPs; estimated 0.2–0.5 GB batch-1 RSS, not measured. PyTorch CPU inference; local/offline when weights are cached. | Small closed-set image classifier after task-specific training. No bounding boxes, retrieval quality guarantee, text prompts, or domain-ready classes out of the box. Suitable fallback for coarse meal/category screening after CivicLens-specific training. |
| **Duplicate-image detection: `ImageHash` pHash (64-bit)** | ImageHash implementation is 2-Clause BSD, permitting commercial use and redistribution with copyright/license notice. No pretrained weights. | Pillow + NumPy + SciPy; CPU-only, tiny in-memory hashes and no model file. Offline. | Flags perceptually similar image pairs using Hamming distance; use SHA-256 for exact byte duplicates. pHash can miss crops/major edits and can conflate visually similar scenes; threshold is a review signal, never proof of fraud. |
| **Zero-shot candidate: OpenAI CLIP `ViT-B/32` / `openai/clip-vit-base-patch32`** | OpenAI code repository is MIT. The Hugging Face card does not state a separate weights license. More significantly, the official model card says deployed use is out of scope and requires thorough in-domain testing, and limits its intended language use to English. Do not ship pending weight-rights and deployment review. | 151M-class model; 605 MB fp32 checkpoint file shown by the model repository. CPU execution is possible through PyTorch but memory/latency would be much higher than MobileNet; estimate >1 GB RSS, unmeasured. Cached files permit offline inference. | Image/text embeddings and prompt-based zero-shot ranking. Sensitive to English wording/taxonomy, fine-grained classes and counting; no box localization. Food and civic classes require an Indian-domain benchmark. Rejected for current primary role because of model-card deployment warnings and unclear separate weight terms. |
| **Small VLM candidate: `HuggingFaceTB/SmolVLM-256M-Instruct`** | Checkpoint is Apache-2.0; keep notices and review upstream component/data terms. Commercial redistribution is permitted under Apache-2.0 obligations. | 256M parameters; official model card's safetensors file is 513 MB. Card reports <1 GB GPU memory for a single image; CPU RAM and latency are not established. Transformers supports local loading and offline use after caching. A conservative CPU RSS planning estimate is 1.5–3 GB, unmeasured. | Image captioning and visual question answering. Could draft a human-reviewed description, but cannot reliably count/locate defects, verify meal contents, measure construction progress, or make factual assertions without grounding. Not selected for routine per-image CPU pipeline until benchmarked. |

## Alternatives and decision notes

- **Selected primary:** `facebook/dinov2-small`; permissive model/weight terms and multi-use embeddings make a single frozen encoder plus small task heads a practical CPU-first foundation. “Shared” means feature reuse, not one universal detector.
- **Selected fallback:** `mobilenet_v3_small` architecture for smaller custom classifiers; use project-trained weights or clear exact upstream weight/data terms first. It is a small fallback after training, not a pretrained CivicLens solution today.
- **Selected duplicate method:** ImageHash pHash, supplemented by exact SHA-256. Similarity outputs route to human review.
- **Rejected as primary:** CLIP `ViT-B/32` due its official deployment caution and unresolved explicit weight license in the inspected model card; Apple `MobileCLIP-S0` due Apple ML Research Model terms restricting model weights and derivatives to non-commercial research.
- **Detection candidate only:** Torchvision MobileNetV3 Faster R-CNN provides a bounded CPU-capable box baseline, but pretrained COCO labels and weight-license scope need review. It is not a ready civic-domain detector.
- **VLM:** SmolVLM is compact relative to large VLMs and Apache-licensed, but 513 MB weights and absent CPU timing make it optional, not a default inference dependency. Keep VLM text as a draft linked to visual evidence and require review.

## Proposed validation experiments for CL-D01-004B

1. Build a licensed, consented, non-identifying benchmark with distinct train/validation/test sites and capture dates. Stratify Indian meal categories, road damage types, garbage visibility, facility defect types, and before/after construction pairs.
2. Compare DINOv2-S frozen embeddings plus linear/k-NN heads against MobileNetV3-Small on per-class precision/recall/F1 and calibrated abstention. For localized findings, fine-tune and test a detector head; report per-class AP and small-object recall.
3. Evaluate English and locally authored class descriptions for any zero-shot candidate, with fixed prompts, negative/ambiguous classes, confusion matrix, and abstention. Do not use CLIP weights until rights and deployment use are cleared.
4. Test pHash and SHA-256 using exact copies plus recompressed, resized, rotated, cropped, and unrelated same-scene images. Select thresholds from false-positive/false-negative trade-offs; keep flags review-only.
5. Benchmark CPU-only batch-1 and small-batch latency, peak RSS, disk size, warm/cold load, and offline inference on the target ARM64 container. Include DINOv2-S, MobileNetV3, Faster R-CNN baseline, and SmolVLM only if available CPU memory/time budgets permit.
6. For progress, compare registered same-site imagery and report changed regions/uncertainty. Do not output percent complete without a separately validated measurement model.

## Feasibility conclusion

**READY for CL-D01-005 architecture** with the above explicit limitations. CPU measurements, pinned model revision, license, and offline result are in the consolidated [CL-D01-004 evidence](../../evidence/CL-D01-004.md). These checks do not validate domain accuracy or production requirements.

## Official sources

- [DINOv2 model card](https://github.com/facebookresearch/dinov2/blob/main/MODEL_CARD.md) and [official model repository/license](https://github.com/facebookresearch/dinov2)
- [DINOv2 Small checkpoint/model card](https://huggingface.co/facebook/dinov2-small)
- [Torchvision Faster R-CNN MobileNetV3-320 model and weight documentation](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_320_fpn.html); [Torchvision license and pretrained-weight notice](https://github.com/pytorch/vision)
- [Torchvision MobileNetV3-Small weights](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.mobilenet_v3_small.html)
- [OpenAI CLIP repository and model card](https://github.com/openai/CLIP)
- [Apple ML-MobileCLIP official repository](https://github.com/apple-aiml-research/ml-mobileclip), [weights/model terms](https://github.com/apple-aiml-research/ml-mobileclip/blob/main/LICENSE_MODELS)
- [SmolVLM-256M-Instruct model card](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct)
- [ImageHash repository and BSD license](https://github.com/JohannesBuchner/imagehash)
