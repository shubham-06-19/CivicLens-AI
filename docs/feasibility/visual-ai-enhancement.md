# Visual candidate enhancement

## Decision

CL-D04-020 adds an optional CPU OWL-ViT candidate adapter for Roads,
Nutrition, Sanitation and Education. It produces text-conditioned boxes for
review. Domain accuracy remains unvalidated and the adapter is disabled until
an operator supplies the pinned local checkpoint. DINOv2 remains the separate
embedding and similarity path.

| Candidate | Code and weights | Decision |
| --- | --- | --- |
| [Google OWL-ViT B/32](https://huggingface.co/google/owlvit-base-patch32) | [Scenic](https://github.com/google-research/scenic/tree/main/scenic/projects/owl_vit) and Transformers code Apache-2.0; model card declares Apache-2.0 weights. Preserve notices on redistribution. | Selected for optional text-conditioned localization. 612,983,940 byte safetensors; CPU inference verified on ARM64 Python 3.12.9. No category accuracy established. |
| [OWL-ViT v2 base](https://huggingface.co/google/owlv2-base-patch16-ensemble) | Model card declares Apache-2.0; Transformers code Apache-2.0. | Similar open vocabulary capability, 619,918,824 byte checkpoint. Deferred to keep one model in the pilot; CPU speed and memory unmeasured. |
| [Torchvision Faster R-CNN MobileNet V3](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_320_fpn.html) | Torchvision BSD-3-Clause; pretrained weight rights require separate review. | COCO labels do not cover the required civic taxonomy. A custom labeled head is needed. CPU capable, unmeasured here. |
| [DINOv2 small](https://huggingface.co/facebook/dinov2-small) | Code and checkpoint Apache-2.0. Existing 88,249,960 byte weights. | Retained for similarity and duplicates. A trained, independently evaluated head is needed for classification; global features alone do not localize defects. |

The selected model ran on ARM64 Python 3.12 with CPU PyTorch. OWLv2 and
Torchvision were assessed from documentation; their ARM64 Python 3.12
execution was not tested here. For planning, allow roughly 1–2 GiB process
memory for either OWL model and 0.5–1.5 GiB for the Torchvision detector;
these are estimates, not measured peaks. DINOv2 remains available in the
existing CPU runtime. Suitable independently annotated boxes for road damage,
Indian meal components, waste and facility defects were unavailable in the
local samples. Obtain permissioned, representative labels before comparing
trained heads or setting domain thresholds.

Commercial reuse of the selected checkpoint is subject to Apache-2.0
obligations and review of input image rights. No new training data or model
weights are committed. A small set of labeled, licensed boxes for each civic
category was not available in the existing local samples. No accuracy,
precision, recall or false-positive rate can be established from this run.

## Operation and review

Set `CIVICLENS_OWL_MODEL_DIR` to a local snapshot of
`google/owlvit-base-patch32` revision
`cbc355fb364588351c5d51c7f74465e8e7ec6f72`. The adapter verifies the
safetensors SHA-256
`4dbe0399f0b7d7c8dddf1535a98769cc30743bebc877aea681998c8d984ce52b`
and loads all files locally on CPU. Supply the matching config, image
preprocessor and tokenizer files. The default threshold is 0.15 and can be
set with `CIVICLENS_OWL_THRESHOLD`. Scores are uncalibrated detector scores.
Quality failures, missing weights and empty results abstain. Suggestions never
change review decisions. Existing authorization, Education privacy approval,
and versioned human review remain required. Boxes use normalized
`x, y, width, height`; reviewers can correct types and boxes. No food safety,
calories, structural safety or health conclusions are inferred.

## Integration handoff

The integration owner must mount the pinned snapshot read-only in the processor
and set `CIVICLENS_OWL_MODEL_DIR` to that mount. Keep existing DINO settings.
Expose `candidate_analysis` from persisted results in the domain review UI,
with the model score labeled uncalibrated. Map suggested types and boxes into
the existing review forms; leave sanitation priority `UNASSESSED` until a
reviewer assigns it. Never submit a suggestion as a confirmed review. Test
authorization, privacy, corrections and audit history in the integrated UI.
Limit concurrent visual jobs based on measured deployment memory.

## Validation

Run `PYTHONPATH=processor python -m pytest processor/tests -q`.
The bounded benchmark accepts repeated `--sample domain=local-path` and
`--output local-path`; set the model directory and offline flags first.
Use permissioned images and preserve attribution. Evaluate against independently
annotated, site-separated samples before enabling routine use. Report per-class
precision, recall, AP, false positives and negatives, and abstention by domain.
