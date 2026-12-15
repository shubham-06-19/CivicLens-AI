FROM civiclens-processor:006b
USER root
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 \
    && python -m pip install --no-cache-dir transformers==4.46.3
COPY processor/app /srv/processor/app
USER processor
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SANITATION_DINO_ENABLED=true
CMD ["uvicorn", "app.domains.sanitation.bootstrap:app", "--host", "0.0.0.0", "--port", "8000"]
