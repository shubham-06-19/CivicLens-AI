# Local intelligence deployment

The base Compose stack keeps local language inference disabled. To enable the
private Qwen CPU model service, add
`-f docker-compose.intelligence.yml` to each Compose command. The service named
`ollama` provides the small Ollama-compatible API through the validated
llama-cpp-python 0.3.16 CPU bridge. It has no published port and requires a
separate bearer token. The backend accepts only the pinned model digest and
renders only approved stored claims. If the service fails or returns an invalid
ordering, answers use the deterministic fallback.

The default image excludes PyTorch and Transformers. Manual review, image
quality checks and hashing remain available. New DINOv2 similarity scores
and OWL suggestions require the separately restricted visual profile. For
trusted evaluation only, append `-f docker-compose.visual.yml` after the base
and intelligence files before `up`. Use the same files for subsequent commands.
The optional profile requires verified read-only model directories, including
the DINOv2 safetensors file. Do not accept uploaded model configurations.
Review [release security](../security/release-security-disposition.md) first.

## Prepare local files

For the evaluator release, use the [Qwen-only instructions](../release/INSTALLATION.md#optional-local-qwen). The historical all-model procedure below also downloads excluded visual weights; it is not the default release path.

Run the existing `scripts/setup/bootstrap-local.sh` if the base local
configuration has not been created. Run `scripts/setup/bootstrap-intelligence.sh`
to append a random service token to the ignored `.env`. Existing values are
preserved. Keep all model files local and outside Git.

Use an isolated Python environment with `huggingface_hub` to fetch the following
public, pinned files only when they are absent. The commands use the official
repositories and verify the two weight checksums. Model terms are Apache-2.0.
Retain license notices if redistributing weights.

```bash
python3 -m venv .venv-model-setup
.venv-model-setup/bin/python -m pip install 'huggingface_hub==0.36.2'
.venv-model-setup/bin/python scripts/setup/fetch-intelligence-models.py
scripts/setup/bootstrap-intelligence.sh
docker compose -f docker-compose.yml -f docker-compose.intelligence.yml up -d --build --wait
```

The script keeps existing snapshots and verifies their weights. DINOv2 uses the
existing `experiments/vision/output/benchmark/hf-cache` cache. If it is stored
elsewhere, set `CIVICLENS_HF_CACHE` to the host cache directory. OWL and Qwen
are read-only binds under `models/`. Avoid committing downloaded files.
The base stack needs the existing local sample datasets and OIDC bootstrap
configuration. The development frontend is at http://localhost:5173 and
Keycloak at http://localhost:8180.

```bash
docker compose -f docker-compose.yml -f docker-compose.intelligence.yml ps
docker compose -f docker-compose.yml -f docker-compose.intelligence.yml down
```

Do not add `-v` when preserving database and artifact volumes. CPU inference is
serialized through a shared file lock. Models remain resident after loading,
so memory is still additive. The LLM container has a 3 GiB limit. Deployment
memory depends on workload and container overhead. Suggestions require human
confirmation, and scores are uncalibrated. Education privacy approval and
existing review authorization remain required.
