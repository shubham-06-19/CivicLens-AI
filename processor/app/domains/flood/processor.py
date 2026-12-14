from __future__ import annotations

import asyncio
import json
import os
import shutil
import uuid
from pathlib import Path

from app.core.errors import ProcessorError
from app.domains.flood.analysis_runner import compact_result, run_analysis, validate_selection


def register(registry, store) -> None:
    registry.register("flood", "analysis", _processor(store))


def _processor(store):
    async def run(request, context):
        try:
            selected = validate_selection(request.parameters)
            if request.parameters.get("acquireBaseline") is True:
                from app.domains.flood.bhoonidhi import acquire_approved_baseline
                await asyncio.to_thread(acquire_approved_baseline)
            context.check_cancelled()
            output = Path(os.environ.get("FLOOD_WORK_ROOT", "/tmp/civiclens-flood")) / str(uuid.uuid4())
            try:
                metadata, directory = await asyncio.to_thread(run_analysis, selected, output)
                context.check_cancelled()
                artifacts = []
                prefix = "civiclens/flood/2024/{}/".format(request.execution_id)
                for path in sorted(directory.iterdir()):
                    if not path.is_file():
                        continue
                    media = "application/json" if path.suffix == ".json" else "application/geo+json" if path.suffix == ".geojson" else "image/png" if path.suffix == ".png" else "image/tiff"
                    ref = store.put(prefix + path.name, path.read_bytes(), media, "flood-" + request.execution_id + "-" + path.stem)
                    artifacts.append(ref.model_dump())
                if not artifacts:
                    raise RuntimeError("Flood analysis did not produce artifacts")
                return {
                    "status": "EXPLORATORY_ONLY", "selection": selected,
                    "analysis": compact_result(metadata), "output_artifacts": artifacts,
                }
            finally:
                shutil.rmtree(output, ignore_errors=True)
        except (ValueError, RuntimeError) as exc:
            raise ProcessorError("FLOOD_ANALYSIS_FAILED", str(exc)[:240], retryable=False) from None
        except Exception:
            raise ProcessorError("FLOOD_ANALYSIS_FAILED", "Flood analysis could not be completed", retryable=False) from None
    return run
