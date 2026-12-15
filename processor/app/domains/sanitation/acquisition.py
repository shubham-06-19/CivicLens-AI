"""Bounded Mapillary catalogue and image access. Tokens never reach image hosts."""
import json
import os
import re
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
from shapely.geometry import Point, shape
from app.core.errors import ProcessorError

FIELDS = "id,captured_at,computed_geometry,computed_compass_angle,creator,sequence,thumb_1024_url"
MAX_IMAGE = 8 * 1024 * 1024


def allowed(url):
    p = urlparse(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and not p.username and not p.password and any(
        host == s or host.endswith("." + s) for s in ("mapillary.com", "fbcdn.net", "fbsbx.com"))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Redirect not permitted")


class ImageRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError("Unapproved image redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_limited(response, size):
    data = response.read(size + 1)
    if len(data) > size:
        raise ValueError("Response exceeds limit")
    return data


def fetch(geometry, start, end, limit):
    token = os.getenv("MAPILLARY_ACCESS_TOKEN", "").strip()
    if not token:
        raise ProcessorError("SANITATION_PROVIDER_NOT_CONFIGURED", "Mapillary access is not configured")
    polygon = shape(geometry)
    query = urlencode({"bbox": ",".join(map(str, polygon.bounds)), "fields": FIELDS, "limit": min(100, limit * 4)})
    req = Request("https://graph.mapillary.com/images?" + query, headers={"Authorization": "OAuth " + token})
    try:
        with build_opener(NoRedirect).open(req, timeout=30) as response:
            body = json.loads(read_limited(response, 1024 * 1024))
        if body.get("error"):
            raise ValueError("Catalogue error")
        selected, seen = [], set()
        for record in body.get("data") or []:
            source_id = str(record.get("id", ""))
            coords = (record.get("computed_geometry") or {}).get("coordinates") or []
            timestamp, url = record.get("captured_at"), record.get("thumb_1024_url", "")
            if not re.fullmatch(r"[0-9]{1,30}", source_id) or source_id in seen or len(coords) < 2 or not isinstance(timestamp, (int, float)) or not allowed(url):
                continue
            lon, lat = float(coords[0]), float(coords[1])
            captured = datetime.fromtimestamp(timestamp / 1000, timezone.utc)
            if not (-180 <= lon <= 180 and -90 <= lat <= 90) or not polygon.covers(Point(lon, lat)) or not start <= captured.date().isoformat() <= end:
                continue
            creator = record.get("creator") or {}
            name = str(creator.get("username") or creator.get("id") or "Mapillary contributor")[:150] if isinstance(creator, dict) else "Mapillary contributor"
            with build_opener(ImageRedirect).open(Request(url), timeout=45) as response:
                data = read_limited(response, MAX_IMAGE)
            selected.append(({"source_id": source_id, "captured_at": captured.isoformat(), "longitude": lon, "latitude": lat,
                              "provider": "Mapillary", "license": "CC BY-SA 4.0",
                              "attribution": name + " · Mapillary · CC BY-SA 4.0",
                              "source_url": "https://www.mapillary.com/app/?pKey=" + source_id}, data))
            seen.add(source_id)
            if len(selected) >= limit:
                break
        return selected
    except HTTPError as exc:
        raise ProcessorError("SANITATION_PROVIDER_HTTP_" + str(exc.code), "Mapillary request failed", exc.code == 429 or exc.code >= 500) from None
    except Exception:
        raise ProcessorError("SANITATION_PROVIDER_UNAVAILABLE", "Mapillary request or image validation failed", True) from None
