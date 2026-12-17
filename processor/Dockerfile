FROM python:3.12.9-slim-bookworm AS foundation

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/srv/processor \
    ARTIFACT_ROOT=/var/lib/civiclens/artifacts

WORKDIR /srv/processor
RUN groupadd --system processor && useradd --system --gid processor --create-home processor \
    && groupadd --system --gid 2000 artifactshare \
    && usermod --append --groups artifactshare processor \
    && mkdir -p /var/lib/civiclens/artifacts \
    && chown -R processor:artifactshare /var/lib/civiclens \
    && chmod 2770 /var/lib/civiclens/artifacts

FROM foundation AS dependencies
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir pip==26.3.1 \
    && python -m venv --without-pip /opt/runtime \
    && python -m pip --python /opt/runtime install --only-binary=:all: --no-cache-dir -r requirements.txt \
    && python -m pip --python /opt/runtime check

FROM foundation AS native
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 \
    && rm -rf /var/lib/apt/lists/*

FROM native AS tests
COPY --from=dependencies /opt/runtime /opt/runtime
COPY requirements.txt ./
COPY requirements-dev.txt ./
RUN python -m pip install --no-cache-dir pip==26.3.1 && python -m pip --python /opt/runtime install --no-cache-dir -r requirements-dev.txt
COPY app ./app
COPY tests ./tests
RUN /opt/runtime/bin/python -m pytest tests -q -p no:cacheprovider

FROM dependencies AS visual-deps
RUN python -m pip --python /opt/runtime install --only-binary=:all: --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.13.0 \
    && python -m pip --python /opt/runtime install --only-binary=:all: --no-cache-dir transformers==4.57.6 \
    && python -m pip --python /opt/runtime check

FROM native AS server
RUN python -m pip uninstall -y pip && rm -rf /usr/local/lib/python3.12/ensurepip
ENV PATH=/opt/runtime/bin:$PATH HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
COPY app ./app
USER processor
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM server AS visual
COPY --from=visual-deps /opt/runtime /opt/runtime

FROM server AS release
COPY --from=dependencies /opt/runtime /opt/runtime
