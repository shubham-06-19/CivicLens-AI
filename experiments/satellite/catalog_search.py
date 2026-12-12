#!/usr/bin/env python3
"""Search a STAC catalogue for Sentinel-2 L2A scenes and report asset metadata."""

import argparse
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from pystac_client import Client


DEFAULT_ENDPOINT = "https://earth-search.aws.element84.com/v1"
DEFAULT_COLLECTION = "sentinel-2-l2a"
DEFAULT_BBOX = [72.895, 19.115, 72.925, 19.140]
DEFAULT_START = "2025-01-01"
DEFAULT_END = "2025-03-31"


def validate_bbox(bbox):
    if len(bbox) != 4:
        raise ValueError("bbox must contain west,south,east,north")
    west, south, east, north = bbox
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("bbox coordinates are invalid or out of order")
    return list(bbox)


def validate_dates(start, end):
    start_date, end_date = date.fromisoformat(start), date.fromisoformat(end)
    if start_date > end_date:
        raise ValueError("start date must not be after end date")
    return f"{start_date.isoformat()}T00:00:00Z/{end_date.isoformat()}T23:59:59Z"


def _asset_match(keys, tokens):
    return next((key for key in keys if any(token in key.lower() for token in tokens)), None)


def extract_item(item, endpoint, collection):
    props = item.properties or {}
    assets = item.assets or {}
    keys = sorted(assets)
    green = _asset_match(keys, ("green", "b03", "_03"))
    nir = _asset_match(keys, ("nir", "b08", "_08"))
    scl = _asset_match(keys, ("scl", "scene-classification", "classi"))
    cloud = props.get("eo:cloud_cover")
    return {
        "provider": urlparse(endpoint).hostname,
        "collection": collection,
        "scene_id": item.id,
        "observation_datetime": props.get("datetime") or props.get("start_datetime"),
        "geometry": item.geometry,
        "bbox": item.bbox,
        "cloud_cover_percent": cloud,
        "asset_keys": keys,
        "green_asset": green,
        "nir_asset": nir,
        "scene_classification_asset": scl,
        "projection": {k: v for k, v in props.items() if k.startswith("proj:")},
        "asset_metadata": {
            key: {
                "type": assets[key].media_type,
                "roles": assets[key].roles,
                "eo_bands": assets[key].extra_fields.get("eo:bands"),
                "raster_bands": assets[key].extra_fields.get("raster:bands"),
            }
            for key in (green, nir, scl) if key
        },
        "source_catalogue": endpoint,
    }


def search_catalog(endpoint, collection, bbox, start, end, max_cloud, limit, timeout=30):
    bbox = validate_bbox(bbox)
    interval = validate_dates(start, end)
    if not 0 <= max_cloud <= 100:
        raise ValueError("max cloud cover must be between 0 and 100")
    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")
    client = Client.open(endpoint, timeout=timeout)
    search = client.search(collections=[collection], bbox=bbox, datetime=interval, limit=limit,
                           query={"eo:cloud_cover": {"lte": max_cloud}})
    items = list(search.items())
    # Recheck cloud locally in case the STAC implementation ignores the query extension.
    scenes = [extract_item(item, endpoint, collection) for item in items
              if item.properties.get("eo:cloud_cover") is None or item.properties["eo:cloud_cover"] <= max_cloud][:limit]
    return {"endpoint": endpoint, "collection": collection, "bbox": bbox, "datetime": interval,
            "max_cloud_cover_percent": max_cloud, "result_limit": limit,
            "retrieved_count": len(scenes), "scenes": scenes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--collection", default=DEFAULT_COLLECTION)
    parser.add_argument("--bbox", nargs=4, type=float, default=DEFAULT_BBOX, metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--start", default=DEFAULT_START)
    parser.add_argument("--end", default=DEFAULT_END)
    parser.add_argument("--max-cloud", type=float, default=20)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("experiments/satellite/output/catalogue-results.json"))
    args = parser.parse_args(argv)
    result = search_catalog(args.endpoint, args.collection, args.bbox, args.start, args.end,
                            args.max_cloud, args.limit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for scene in result["scenes"]:
        print(f"{scene['scene_id']} | {scene['observation_datetime']} | cloud={scene['cloud_cover_percent']}%")
        print(f"  assets={', '.join(scene['asset_keys'])}")
        print(f"  green={scene['green_asset']} nir={scene['nir_asset']} scl={scene['scene_classification_asset']}")
    print(f"Retrieved {result['retrieved_count']} scenes; wrote {args.output}")


if __name__ == "__main__":
    main()
