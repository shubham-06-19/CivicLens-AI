FROM python:3.12.9-slim-bookworm AS build
ENV CMAKE_ARGS="-DGGML_CUDA=OFF -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF" CMAKE_BUILD_PARALLEL_LEVEL=2
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip wheel --no-cache-dir --wheel-dir /wheels llama-cpp-python==0.3.16

FROM python:3.12.9-slim-bookworm
COPY --from=build /wheels /wheels
RUN python -m pip install --no-index --find-links=/wheels llama-cpp-python==0.3.16 \
    && python -m pip uninstall -y pip \
    && rm -rf /usr/local/lib/python3.12/ensurepip /wheels && groupadd --gid 2000 artifactshare \
    && useradd --system --gid artifactshare --create-home inference \
    && mkdir -p /var/lib/civiclens/artifacts \
    && chown inference:artifactshare /var/lib/civiclens/artifacts \
    && chmod 2770 /var/lib/civiclens/artifacts
WORKDIR /srv
COPY experiments/local-llm/serve_cpu.py ./serve_cpu.py
COPY processor/app/vision/inference_guard.py ./inference_guard.py
USER inference
CMD ["python", "serve_cpu.py", "--host", "0.0.0.0", "--model", "/models/qwen.gguf"]
