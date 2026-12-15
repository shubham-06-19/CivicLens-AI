"""Exercise the Roads processor and shared artifact store with an operator cache."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "processor"))
from app.core.artifacts import LocalArtifactStore
from app.core.models import ArtifactRef
from app.domains.roads.processor import run


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--output",type=Path,default=ROOT / "experiments/roads/output/processor-artifacts")
    args=parser.parse_args()
    os.environ["ROADS_INPUT_ROOT"]=str(args.cache.resolve())
    store=LocalArtifactStore(args.output)
    parameters={"startDate":"2015-01-01","endDate":"2022-12-31","sourceMode":"CACHE","maxImages":25,
                "geometry":{"type":"Polygon","coordinates":[[[72.895,19.115],[72.925,19.115],
                    [72.925,19.140],[72.895,19.140],[72.895,19.115]]]}}
    started=time.monotonic()
    result=run(parameters,"roads-local-check","execution-1",store)
    for ref in result["output_artifacts"]:
        store.read(ArtifactRef.model_validate(ref))
    print(json.dumps({"verified_artifacts":len(result["output_artifacts"]),"summary":result["summary"]["summary"],
                      "duration_seconds":time.monotonic()-started},indent=2))


if __name__=="__main__": main()
