# Reuse the foundation processor image and add the CPU visual runtime.
FROM civiclens-processor:006b
USER root
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 \
    && python -m pip install --no-cache-dir transformers==4.46.3
COPY processor/app /srv/processor/app
USER processor
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 NUTRITION_DINO_ENABLED=true
CMD ["uvicorn", "app.domains.nutrition.bootstrap:app", "--host", "0.0.0.0", "--port", "8000"]
