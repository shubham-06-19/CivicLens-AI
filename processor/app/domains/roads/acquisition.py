"""Bounded Mapillary access and a verified local sample reader."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from PIL import Image
from shapely.geometry import Point, shape

from app.core.errors import ProcessorError

API = "https://graph.mapillary.com/images"
LICENSE = "CC BY-SA 4.0"
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_RESPONSE_BYTES = 1024 * 1024
FIELDS = "id,captured_at,computed_geometry,computed_compass_angle,creator,sequence,thumb_1024_url"


def _error(code, message, retryable=False):
    return ProcessorError(code, message, retryable)


def _id(value):
    value = str(value)
    if not re.fullmatch(r"[0-9]{1,30}", value):
        raise ValueError("Invalid Mapillary image identifier")
    return value


def _cdn_url(url):
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return (parsed.scheme == "https" and not parsed.username and not parsed.password
            and any(host == suffix or host.endswith("." + suffix)
                    for suffix in ("mapillary.com", "fbcdn.net", "fbsbx.com")))


class _CdnRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _cdn_url(newurl):
            raise ValueError("Unapproved image redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _read_limited(response, limit):
    data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Response exceeds size limit")
    return data


def _entry(record, data):
    image_id = _id(record["image_id"])
    lon, lat = float(record["longitude"]), float(record["latitude"])
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("Invalid image coordinates")
    captured = datetime.fromisoformat(str(record["captured_at"]).replace("Z", "+00:00"))
    if captured.tzinfo is None:
        raise ValueError("Capture time must include a timezone")
    captured = captured.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if len(data) > MAX_IMAGE_BYTES or not data:
        raise ValueError("Image size is outside the permitted range")
    with Image.open(io.BytesIO(data)) as image:
        if image.width * image.height > 20_000_000 or image.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError("Unsupported image format or dimensions")
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        width, height = image.size
        image.load()
    digest = hashlib.sha256(data).hexdigest()
    if record.get("sha256") and record["sha256"] != digest:
        raise ValueError("Image checksum does not match its manifest")
    source_url = "https://www.mapillary.com/app/?pKey=" + image_id
    attribution = str(record.get("attribution") or (image_id + " by " + str(
        record.get("contributor_username") or "Mapillary contributor") + ", Mapillary, CC BY-SA 4.0"))[:1000]
    heading = record.get("heading_degrees", record.get("computed_compass_angle"))
    heading = float(heading) if isinstance(heading, (int, float)) and 0 <= heading < 360 else None
    profile = record.get("contributor_profile_url")
    parsed_profile = urlparse(profile) if isinstance(profile, str) else None
    if not parsed_profile or parsed_profile.scheme != "https" or parsed_profile.hostname not in ("mapillary.com", "www.mapillary.com"):
        profile = None
    return {"image_id": image_id, "longitude": lon, "latitude": lat, "captured_at": captured,
            "sequence_id": str(record.get("sequence_id") or "unknown")[:100],
            "heading_degrees": heading, "contributor_profile_url": profile,
            "source_url": source_url, "attribution": attribution, "license": LICENSE,
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/", "sha256": digest,
            "width": width, "height": height, "byte_size": len(data)}


def _eligible(entry, polygon, start, end):
    return (polygon.covers(Point(entry["longitude"], entry["latitude"]))
            and start <= entry["captured_at"][:10] <= end)


def read_cache(root: Path, geometry: dict, start: str, end: str, limit: int):
    """Only read the fixed manifest and ID-named images beneath an operator-owned root."""
    polygon = shape(geometry)
    try:
        manifest = json.loads((root / "acquisition-manifest.json").read_text())
        if manifest.get("provider") != "Mapillary":
            raise ValueError("Unexpected cache provider")
        records = manifest["images"]
        selected = []
        seen = set()
        for record in records:
            image_id = _id(record["image_id"])
            if image_id in seen:
                continue
            # Filter metadata before opening image files.
            if not _eligible(record, polygon, start, end):
                continue
            path = root / "images" / (image_id + ".jpg")
            if path.is_symlink() or not path.resolve().is_relative_to((root / "images").resolve()):
                raise ValueError("Invalid cached image path")
            with path.open("rb") as stream:
                data = _read_limited(stream, MAX_IMAGE_BYTES)
            selected.append((_entry(record, data), data))
            seen.add(image_id)
            if len(selected) >= limit:
                break
        return selected
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        raise _error("ROADS_CACHE_INVALID", "Road imagery cache is missing or invalid") from exc


def fetch_mapillary(geometry: dict, start: str, end: str, limit: int):
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN", "").strip()
    if not token:
        raise _error("ROADS_PROVIDER_NOT_CONFIGURED", "Mapillary access is not configured")
    bbox = shape(geometry).bounds
    query = urlencode({"bbox": ",".join(str(v) for v in bbox), "fields": FIELDS, "limit": min(200, limit * 4)})
    request = Request(API + "?" + query, headers={"Authorization": "OAuth " + token})
    try:
        # Never forward OAuth to an image host or redirect target.
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                raise ValueError("Catalogue redirects are not allowed")
        with build_opener(NoRedirect).open(request, timeout=30) as response:
            body = json.loads(_read_limited(response, MAX_RESPONSE_BYTES))
        if body.get("error"):
            raise ValueError("Catalogue error")
        records = body.get("data") or []
        polygon, selected, seen = shape(geometry), [], set()
        for record in records:
            image_id = _id(record["id"])
            coords = (record.get("computed_geometry") or {}).get("coordinates") or []
            timestamp = record.get("captured_at")
            url = record.get("thumb_1024_url", "")
            if image_id in seen or len(coords) < 2 or not isinstance(timestamp, (int, float)) or not _cdn_url(url):
                continue
            creator = record.get("creator") or {}
            sequence = record.get("sequence")
            creator_id = str(creator.get("id") or "") if isinstance(creator, dict) else ""
            item = {"image_id": image_id, "longitude": coords[0], "latitude": coords[1],
                    "captured_at": datetime.fromtimestamp(timestamp / 1000, timezone.utc).isoformat(),
                    "computed_compass_angle": record.get("computed_compass_angle"),
                    "contributor_profile_url": "https://www.mapillary.com/app/user/" + creator_id if creator_id.isdigit() else None,
                    "sequence_id": sequence.get("id") if isinstance(sequence, dict) else sequence,
                    "contributor_username": creator.get("username") if isinstance(creator, dict) else None}
            if not _eligible(item, polygon, start, end):
                continue
            with build_opener(_CdnRedirect).open(Request(url), timeout=45) as response:
                data = _read_limited(response, MAX_IMAGE_BYTES)
            selected.append((_entry(item, data), data))
            seen.add(image_id)
            if len(selected) >= limit:
                break
        return selected
    except HTTPError as exc:
        raise _error("ROADS_PROVIDER_HTTP_" + str(exc.code), "Mapillary request failed", exc.code == 429 or exc.code >= 500) from None
    except Exception:
        # Signed URLs, headers and provider response bodies must never enter job errors.
        raise _error("ROADS_PROVIDER_UNAVAILABLE", "Mapillary request or image validation failed", True) from None
