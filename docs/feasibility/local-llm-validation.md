# Local evidence-grounded intelligence

## Decision

Use Qwen2.5-1.5B-Instruct Q4_K_M for optional CPU-assisted ordering of authoritative claims. The [official model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) identifies Apache-2.0 licensing. The [pinned revision](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) supplies `qwen2.5-1.5b-instruct-q4_k_m.gguf`, 1,117,320,736 bytes, SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. Retain the model license and notices when redistributing weights. The 3B Qwen2.5 variant has separate research licensing, so it was not selected. A larger 7B model was not needed for this bounded task and was not benchmarked.

## Grounding and security

The existing query engine resolves intent, checks authorized area scope, retrieves findings and evidence, and calculates values deterministically. Optional local inference receives only approved claim text and finding IDs. It returns a permutation of integer IDs. The application renders the original claims and citations, validates the exact claim multiset and falls back to deterministic output on malformed, altered or unavailable responses. The model cannot create new measurements or citations. This intentionally limits free-form generation.

The adapter accepts only loopback or the internal `ollama` host, pins the configured model digest, disables GPU inference, limits context and concurrent requests, bounds response bodies and applies timeouts. Reviewed visual findings use the caller's authorization through existing domain APIs, with bounded lookups and no redirect following. Missing reviews and unsupported conclusions abstain. Review retrieval depends on the backend's loopback HTTP listener and existing domain permissions. It does not establish automated recognition, safety, consumption or causal effects.

The engine distinguishes exploratory Flood and Heat results, incomplete coverage, human-reviewed visual candidates and atmospheric optical thickness. AOT does not establish surface AQI. Differing observations and missing data limit comparison. Public citations and recorded uncertainty remain authoritative.

## Measured evaluation

An actual CPU-only [llama.cpp Python binding](https://github.com/abetlen/llama-cpp-python) bridge ran the pinned GGUF locally with `llama-cpp-python==0.3.16`, GPU layers zero, context 2048 and at most four threads. Initialization took 27.674 s. A direct generation took 1.059 s, first token 0.660 s, 12 output tokens, about 30.0 tokens/s after the first token, peak process RSS 1,449.2 MiB. These are single-run measurements, not a latency guarantee.

The final Java evaluation accepted local inference for nine analytical domain contexts and one cross-domain Intelligence summary. In the final run, single-context request times were 0.830–1.197 s, with the cross-domain request at 4.016 s. Across these ten requests the median was 0.895 s and nearest-rank P95 was 4.016 s. All expected claim text and citations matched. Evaluation used a mocked repository with public example values and synthetic identifiers, scopes and fixture dates. Live database authorization and real authenticated records were unavailable because Docker was stopped. The Ollama CLI/service was unavailable. The bridge exercises the Ollama-compatible HTTP adapter with actual inference; native Ollama deployment remains unverified.

## Reproduction and integration

Run the bridge with a locally provisioned, checksum-verified GGUF and a CPU-only installation of the pinned Python binding.

```sh
CMAKE_ARGS="-DGGML_METAL=OFF -DGGML_NATIVE=OFF" python3.12 -m pip install llama-cpp-python==0.3.16
python3.12 experiments/local-llm/serve_cpu.py --model /absolute/path/qwen2.5-1.5b-instruct-q4_k_m.gguf
CIVICLENS_LLM_EVAL=1 mvn -f backend/pom.xml clean verify
```

The integration owner can enable a private Ollama service with `CIVICLENS_OLLAMA_ENABLED=true`, `CIVICLENS_OLLAMA_URL=http://ollama:11434`, `CIVICLENS_OLLAMA_MODEL` set to the imported model name, and `CIVICLENS_OLLAMA_DIGEST` set to its full manifest digest from `/api/tags`. Import the verified GGUF using an Ollama Modelfile with a local `FROM` path and `ollama create`. The Ollama manifest digest differs from the GGUF checksum. Keep the service on the private network, persist its model cache and configure CPU execution. The evaluation bridge is loopback-only and is not a production server. With the feature disabled, the deterministic path remains available.
