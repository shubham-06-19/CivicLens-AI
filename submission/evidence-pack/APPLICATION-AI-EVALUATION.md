# Application AI evaluation

These models run in CivicLens. Their use is separate from the model used to develop the repository.

| Method | Observed result | Decision and limitation |
| --- | --- | --- |
| DINOv2 small | 20 attributed images produced normalized 384-dimensional CPU embeddings and offline reload passed | Apache-2.0. Similarity is useful for review, without validated civic class labels. [Benchmark](../../evidence/CL-D01-004C.md) |
| OWL-ViT base patch32 | Initial evaluation used eight sample uses across four domains. One rice suggestion scored 0.1706 and the rest abstained | Apache-2.0. Scores are uncalibrated, with no verified task boxes. Later authenticated checks included abstentions. Visual overlay excluded from default release. [Evaluation](../../evidence/CL-D04-020.md) |
| Qwen2.5-1.5B-Instruct Q4_K_M | CPU bridge evaluation recorded ten bounded claim-ordering requests. Integrated checks later returned local model answers with citations and numerical validation | Apache-2.0. The runtime can reorder approved claims only. Private optional service, pinned weight checksum. [Evaluation](../../evidence/CL-D04-021.md), [integration](../../evidence/CL-D04-023.md) |
| Deterministic fallback | Unsupported prediction and prompt injection abstained in integration checks | Uses authorized stored findings. Default base deployment works without weights. [Acceptance](../../evidence/CL-D04-023.md) |
| SHA-256 and perceptual hash | Exact duplicates and transformed variants were tested. Cropping can evade pHash | Hash matches and similarity support review, not identity or defect classification. [Visual closure](../../evidence/CL-D01-004.md) |

DINOv2 revision ed25f3a31f01632728cabb09d1542f84ab7b0056 and OWL-ViT revision cbc355fb364588351c5d51c7f74465e8e7ec6f72 are recorded in the source evidence. Qwen revision 91cad51170dc346986eccefdc2dd33a9da36ead9 and its checksum appear in the LLM record. No weights are bundled. CPU measurements describe the tested host and workloads. No automatic visual classification accuracy was established.
