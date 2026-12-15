FROM python:3.12.9-slim-bookworm AS foundation

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/srv/processor \
    ARTIFACT_ROOT=/var/lib/civiclens/artifacts

WORKDIR /srv/processor
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libgdal-dev gdal-bin \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system processor && useradd --system --gid processor --create-home processor \
    && mkdir -p /var/lib/civiclens/artifacts \
    && chown -R processor:processor /var/lib/civiclens

COPY requirements.txt requirements-dev.txt ./
RUN export GDAL_VERSION="$(gdal-config --version)" \
    && python -m pip install --no-cache-dir --upgrade pip==25.0.1 \
    && python -m pip install --no-cache-dir --retries 5 --timeout 120 -r requirements-dev.txt

RUN groupadd --system --gid 2000 artifactshare \
    && usermod --append --groups artifactshare processor \
    && chown -R processor:artifactshare /var/lib/civiclens \
    && chmod 2770 /var/lib/civiclens/artifacts

COPY app ./app
COPY tests ./tests
RUN python -m pytest tests -q
USER processor
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM foundation AS visual
USER root
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 \
    && python -m pip install --no-cache-dir transformers==4.46.3
USER processor
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 CIVICLENS_DINO_ENABLED=true
