#!/usr/bin/env python3
"""Acquire a bounded, attributed Mapillary image sample for local Roads feasibility."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

API = "https://graph.mapillary.com/images"
AOI = (72.895, 19.115, 72.925, 19.140)  # west, south, east, north; Powai
DEFAULT_OUTPUT = Path("experiments/vision/output/roads")
FIELDS = "id,captured_at,computed_geometry,creator,sequence,thumb_1024_url"
LICENSE = "CC BY-SA 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
MAPILLARY_LICENSE_URL = "https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data"


def _token() -> str:
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN")
    if token:
        return token.strip()
    env_file = Path(".env")
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            stripped = line.lstrip()
            if not stripped or stripped.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "MAPILLARY_ACCESS_TOKEN":
                return value.strip().strip('"').strip("'")
    raise RuntimeError("MAPILLARY_ACCESS_TOKEN is not configured")


def _safe_json(response):
    try:
        return response.json()
    except ValueError:
        raise RuntimeError("Mapillary API returned a non-JSON response (HTTP {})".format(response.status_code)) from None


def _fetch_metadata(session: requests.Session, bbox, token: str, limit: int):
    response = session.get(API, headers={"Authorization": "OAuth " + token},
                           params={"bbox": ",".join(str(v) for v in bbox),
                                   "fields": FIELDS, "limit": limit}, timeout=45)
    body = _safe_json(response)
    if not response.ok:
        error = body.get("error") or {}
        # Deliberately omit request URLs, headers, and token-bearing data.
        raise RuntimeError("Mapillary metadata request failed: HTTP {} error={} type={} message={}".format(
            response.status_code, error.get("code"), error.get("type"), error.get("message")))
    if body.get("error"):
        error = body["error"]
        raise RuntimeError("Mapillary metadata error: code={} type={} message={}".format(
            error.get("code"), error.get("type"), error.get("message")))
    return body.get("data") or []


def _coordinates(record):
    point = (record.get("computed_geometry") or {}).get("coordinates") or []
    if len(point) < 2:
        return None
    lon, lat = float(point[0]), float(point[1])
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        return None
    return lon, lat


def _capture_time(record):
    value = record.get("captured_at")
    if not isinstance(value, (int, float)):
        return None
    return datetime.fromtimestamp(value / 1000.0, tz=timezone.utc)


def _sequence_id(record):
    sequence = record.get("sequence")
    if isinstance(sequence, str):
        return sequence
    if isinstance(sequence, dict):
        return str(sequence.get("id") or "unknown")
    return "unknown"


def _select(records, count, bbox):
    west, south, east, north = bbox
    candidates = []
    seen = set()
    for record in records:
        image_id = str(record.get("id", ""))
        point = _coordinates(record)
        capture = _capture_time(record)
        if (not image_id or image_id in seen or point is None or capture is None
                or not record.get("thumb_1024_url")):
            continue
        lon, lat = point
        if not (west <= lon <= east and south <= lat <= north):
            continue
        creator = record.get("creator") or {}
        if not isinstance(creator, dict):
            creator = {}
        normalized = dict(record)
        normalized["_lon"], normalized["_lat"] = lon, lat
        normalized["_captured"] = capture
        normalized["_sequence_id"] = _sequence_id(record)
        normalized["_creator"] = creator
        candidates.append(normalized)
        seen.add(image_id)
    if len(candidates) < count:
        raise RuntimeError("Mapillary returned {} usable images inside the requested bbox; {} required".format(
            len(candidates), count))

    # Greedy farthest-point sampling in local metres, with a per-sequence cap to
    # reduce adjacent-frame clustering. This is a sample-selection rule only.
    lat_mid = (south + north) / 2
    def xy(record):
        return (record["_lon"] * 111320 * __import__("math").cos(__import__("math").radians(lat_mid)),
                record["_lat"] * 111320)
    center = ((west + east) / 2, (south + north) / 2)
    center_xy = (center[0] * 111320 * __import__("math").cos(__import__("math").radians(lat_mid)),
                 center[1] * 111320)
    selected = []
    seq_counts = {}
    remaining = candidates[:]
    while len(selected) < count:
        eligible = [item for item in remaining if seq_counts.get(item["_sequence_id"], 0) < 3]
        if not eligible:
            eligible = remaining
        if not selected:
            chosen = max(eligible, key=lambda item: ((xy(item)[0]-center_xy[0])**2
                                                     + (xy(item)[1]-center_xy[1])**2,
                                                     item["_captured"].timestamp()))
        else:
            def score(item):
                px, py = xy(item)
                return min((px-xy(old)[0])**2 + (py-xy(old)[1])**2 for old in selected)
            chosen = max(eligible, key=lambda item: (score(item), item["_captured"].timestamp()))
        selected.append(chosen)
        seq_counts[chosen["_sequence_id"]] = seq_counts.get(chosen["_sequence_id"], 0) + 1
        remaining.remove(chosen)
    return selected


def _download(session, record, path):
    response = session.get(record["thumb_1024_url"], timeout=45, stream=True)
    if not response.ok:
        # Do not print or persist the thumbnail URL; return only sanitized status metadata.
        raise RuntimeError("Mapillary image retrieval failed for image {}: HTTP {} content-type={}".format(
            record["id"], response.status_code, response.headers.get("Content-Type", "unknown")))
    content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
    if not content_type.startswith("image/"):
        raise RuntimeError("Mapillary image retrieval failed for image {}: HTTP {} unexpected content-type={}".format(
            record["id"], response.status_code, content_type or "missing"))
    digest = hashlib.sha256()
    total = 0
    with path.open("wb") as output:
        for chunk in response.iter_content(64 * 1024):
            if not chunk:
                continue
            output.write(chunk)
            digest.update(chunk)
            total += len(chunk)
    if total == 0:
        path.unlink(missing_ok=True)
        raise RuntimeError("Mapillary image retrieval returned an empty body for image {}".format(record["id"]))
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            width, height = image.size
            image_format = image.format
    except Exception as exc:
        path.unlink(missing_ok=True)
        raise RuntimeError("Downloaded Mapillary image {} failed image validation ({})".format(
            record["id"], type(exc).__name__)) from None
    return {"width": int(width), "height": int(height), "format": image_format,
            "bytes": total, "sha256": digest.hexdigest(), "content_type": content_type}


def _contact_sheet(entries, path):
    columns, cell_w, image_h, label_h = 4, 320, 210, 44
    rows = (len(entries) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_w, rows * (image_h + label_h)), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, entry in enumerate(entries):
        image_path = Path(entry["local_path"])
        with Image.open(image_path) as source:
            image = ImageOps.fit(source.convert("RGB"), (cell_w, image_h))
        x, y = (index % columns) * cell_w, (index // columns) * (image_h + label_h)
        sheet.paste(image, (x, y))
        draw.text((x + 5, y + image_h + 3), "{} | {}".format(entry["image_id"], entry["captured_at"][:10]),
                  fill="black", font=font)
        draw.text((x + 5, y + image_h + 20), "{:.5f}, {:.5f}".format(entry["longitude"], entry["latitude"]),
                  fill="black", font=font)
    sheet.save(path, format="JPEG", quality=88, optimize=True)


def acquire(output_dir=DEFAULT_OUTPUT, bbox=AOI, count=20):
    if not 15 <= count <= 25:
        raise ValueError("image count must be between 15 and 25")
    token = _token()
    started = time.monotonic()
    output_dir = Path(output_dir)
    images_dir = output_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    with requests.Session() as session:
        records = _fetch_metadata(session, bbox, token, 200)
        selected = _select(records, count, bbox)
        entries = []
        for record in selected:
            image_id = str(record["id"])
            path = images_dir / (image_id + ".jpg")
            image_info = _download(session, record, path)
            creator = record["_creator"]
            username = creator.get("username") or "Mapillary contributor"
            creator_id = str(creator.get("id") or "")
            image_page = "https://www.mapillary.com/app/?pKey={}".format(image_id)
            profile_url = ("https://www.mapillary.com/app/user/{}".format(creator_id)
                           if creator_id else None)
            entries.append({
                "image_id": image_id,
                "source_url": image_page,
                "captured_at": record["_captured"].isoformat().replace("+00:00", "Z"),
                "longitude": record["_lon"], "latitude": record["_lat"],
                "sequence_id": record["_sequence_id"],
                "contributor_username": username,
                "contributor_id": creator_id or None,
                "contributor_profile_url": profile_url,
                "license": LICENSE, "license_url": LICENSE_URL,
                "provider_license_guidance_url": MAPILLARY_LICENSE_URL,
                "attribution": "{} by {} (Mapillary), licensed under CC BY-SA 4.0; source {}".format(
                    image_id, username, image_page),
                "retrieved_asset": "1024-pixel thumbnail; temporary asset URL not persisted",
                "local_path": str(path), **image_info,
            })
    hashes = {}
    for entry in entries:
        hashes.setdefault(entry["sha256"], []).append(entry["image_id"])
    duplicate_groups = [ids for ids in hashes.values() if len(ids) > 1]
    _contact_sheet(entries, output_dir / "contact-sheet.jpg")
    capture_dates = [entry["captured_at"] for entry in entries]
    lons = [entry["longitude"] for entry in entries]
    lats = [entry["latitude"] for entry in entries]
    manifest = {
        "task_id": "CL-D01-004B-R1", "provider": "Mapillary", "status": "ACQUIRED",
        "api_endpoint": API, "query_bbox_wgs84": list(bbox), "query_limit": 200,
        "authentication": "OAuth access token supplied through Authorization header; token not persisted",
        "image_count": len(entries), "captured_at_min": min(capture_dates),
        "captured_at_max": max(capture_dates),
        "geographic_coverage_bbox_wgs84": [min(lons), min(lats), max(lons), max(lats)],
        "license": LICENSE, "license_url": LICENSE_URL,
        "attribution_guidance": "Image title/link by contributor username/profile link, licensed under CC BY-SA.",
        "total_image_bytes": sum(entry["bytes"] for entry in entries),
        "exact_duplicate_groups_sha256": duplicate_groups,
        "unique_sha256_count": len(hashes),
        "unique_image_id_count": len({entry["image_id"] for entry in entries}),
        "unique_sequence_count": len({entry["sequence_id"] for entry in entries}),
        "outputs": {"images_directory": str(images_dir),
                    "manifest": str(output_dir / "acquisition-manifest.json"),
                    "contact_sheet": str(output_dir / "contact-sheet.jpg")},
        "duration_seconds": round(time.monotonic() - started, 3),
        "images": entries,
    }
    (output_dir / "acquisition-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=20)
    args = parser.parse_args()
    result = acquire(count=args.count)
    print(json.dumps({k: v for k, v in result.items() if k != "images"}, indent=2, ensure_ascii=False))
    print("Images:")
    for item in result["images"]:
        print("{} {} {} {} {} bytes".format(item['image_id'], item['captured_at'],
                                            item['latitude'], item['longitude'], item['bytes']))
