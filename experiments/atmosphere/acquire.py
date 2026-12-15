"""Bounded STAC search and product download for the S5P-PAL AOT PoC."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

CATALOG = "https://data-portal.s5p-pal.com/api/s5p-l2"
SEARCH = CATALOG + "/search"
AOI = [72.35, 18.45, 73.55, 19.55]
COLLECTION = "L2__AER_OT"
MAX_PRODUCT_BYTES = 150_000_000


def search_day(day: str, limit: int = 10) -> list[dict]:
    parsed = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    start = parsed.isoformat().replace("+00:00", "Z")
    end = parsed.replace(hour=23, minute=59, second=59).isoformat().replace("+00:00", "Z")
    body = {"collections": [COLLECTION], "datetime": start + "/" + end,
            "bbox": AOI, "limit": max(1, min(10, int(limit)))}
    request = Request(SEARCH, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "Accept": "application/geo+json",
        "User-Agent": "CivicLens-Atmosphere-PoC/0.1"})
    with urlopen(request, timeout=45) as response:
        if response.status != 200:
            raise RuntimeError("Catalogue returned HTTP {}".format(response.status))
        features = json.load(response).get("features", [])
    result = []
    for feature in features:
        properties = feature.get("properties", {})
        asset = feature.get("assets", {}).get("product", {})
        href = asset.get("href")
        size = int(asset.get("file:size", 0))
        if not href or not href.startswith("https://") or size <= 0 or size > MAX_PRODUCT_BYTES:
            continue
        result.append({"id": feature["id"], "observed_at": properties.get("start_datetime"),
                       "end_at": properties.get("end_datetime"), "orbit": properties.get("s5p:orbit"),
                       "collection": COLLECTION, "media_type": asset.get("type"),
                       "expected_bytes": size, "download_url": href})
    return result


def download(item: dict, destination: Path) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = Request(item["download_url"], headers={"User-Agent": "CivicLens-Atmosphere-PoC/0.1"})
    started = time.monotonic()
    digest = hashlib.sha256()
    byte_count = 0
    try:
        with urlopen(request, timeout=90) as response, destination.open("wb") as out:
            if response.status != 200:
                raise RuntimeError("Product download returned HTTP {}".format(response.status))
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                byte_count += len(block)
                if byte_count > item["expected_bytes"] or byte_count > MAX_PRODUCT_BYTES:
                    raise RuntimeError("Product exceeded catalogue size bound")
                digest.update(block)
                out.write(block)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    if byte_count != item["expected_bytes"]:
        destination.unlink(missing_ok=True)
        raise RuntimeError("Downloaded byte count does not match STAC metadata")
    return {"path": str(destination), "bytes": byte_count, "sha256": digest.hexdigest(),
            "duration_seconds": round(time.monotonic() - started, 3)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dates", nargs="+", required=True, help="One or two YYYY-MM-DD dates")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "output" / "source")
    args = parser.parse_args()
    if len(args.dates) not in (1, 2):
        parser.error("download is bounded to one primary and one comparison observation")
    manifest = {"provider": "S5P-PAL STAC", "collection": COLLECTION,
                "aoi_bbox_wgs84": AOI, "search_results": [], "downloads": [],
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat()}
    try:
        for day in args.dates:
            choices = search_day(day, 10)
            if not choices:
                raise RuntimeError("No product assets found for requested date {}".format(day))
            # One granule is downloaded for each bounded date; catalogue order is retained.
            item = choices[0]
            local = args.output / (item["id"] + ".nc")
            acquired = download(item, local)
            safe_item = {k: v for k, v in item.items() if k != "download_url"}
            manifest["search_results"].append(safe_item)
            manifest["downloads"].append({"scene_id": item["id"],
                                          "observed_at": item["observed_at"],
                                          "orbit": item["orbit"], **acquired})
            print("downloaded", item["id"], acquired["bytes"], "bytes", acquired["duration_seconds"], "seconds")
    except (HTTPError, OSError, ValueError, RuntimeError) as exc:
        print("acquisition_failed:", type(exc).__name__, str(exc), file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    (args.output.parent / "acquisition-manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
