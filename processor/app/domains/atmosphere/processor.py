"""Private processor operation for a bounded S5P-PAL AER_OT regional analysis."""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from datetime import date, datetime, time, timezone
from pathlib import Path
from app.core import provider
from urllib.error import HTTPError
from urllib.request import Request

from app.core.errors import ProcessorError
from .aot import read_granule
from .analysis import MMR_BOUNDS, summarize, write_outputs

SEARCH = "https://data-portal.s5p-pal.com/api/s5p-l2/search"
MAX_PRODUCT_BYTES = 150_000_000


def validate_parameters(parameters: dict) -> tuple[tuple[float, float, float, float], date, date | None, dict | None]:
    if parameters.get("calculateAqi") or parameters.get("deriveAqi"):
        raise ProcessorError("ATMOSPHERE_AQI_UNSUPPORTED", "AOT does not support AQI calculation")
    if parameters.get("product") != "AEROSOL_OPTICAL_THICKNESS":
        raise ProcessorError("ATMOSPHERE_PRODUCT_UNSUPPORTED", "Only the verified S5P AOT product is available")
    bounds = tuple(parameters.get("bbox", MMR_BOUNDS))
    if len(bounds) != 4:
        raise ProcessorError("ATMOSPHERE_AOI_INVALID", "AOI must be a WGS84 bounding box")
    west, south, east, north = map(float, bounds)
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ProcessorError("ATMOSPHERE_AOI_INVALID", "AOI bounds are invalid")
    try:
        observed_text = str(parameters["observationDate"])
        compare_text = str(parameters["comparisonDate"]) if parameters.get("comparisonDate") else None
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", observed_text) or (
                compare_text and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", compare_text)):
            raise ValueError("not an ISO calendar date")
        observed = date.fromisoformat(observed_text)
        compare = date.fromisoformat(compare_text) if compare_text else None
    except (KeyError, ValueError, TypeError):
        raise ProcessorError("ATMOSPHERE_DATE_INVALID", "Observation dates must use YYYY-MM-DD") from None
    if compare and abs((observed - compare).days) > 366:
        raise ProcessorError("ATMOSPHERE_DATE_RANGE_INVALID", "Comparison dates must be within one year")
    geometry = parameters.get("aoiGeometry")
    if geometry is not None:
        if not isinstance(geometry, dict) or geometry.get("type") not in ("Polygon", "MultiPolygon"):
            raise ProcessorError("ATMOSPHERE_AOI_INVALID", "AOI geometry must be a Polygon or MultiPolygon")
        try:
            from shapely.geometry import shape
            parsed = shape(geometry)
            if parsed.is_empty or not parsed.is_valid or parsed.geom_type not in ("Polygon", "MultiPolygon"):
                raise ValueError("invalid geometry")
        except Exception:
            raise ProcessorError("ATMOSPHERE_AOI_INVALID", "AOI geometry is invalid") from None
    return (west, south, east, north), observed, compare, geometry


def _utc_day_interval(day: date) -> str:
    start = datetime.combine(day, time.min, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    end = datetime.combine(day, time(23, 59, 59), tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    return start + "/" + end


def _search(day: date, bbox: tuple[float, float, float, float]) -> dict:
    body = json.dumps({"collections": ["L2__AER_OT"], "datetime": _utc_day_interval(day),
                       "bbox": bbox, "limit": 10}).encode()
    request = Request(SEARCH, data=body, headers={"Content-Type": "application/json",
        "Accept": "application/geo+json", "User-Agent": "CivicLens-Atmosphere/0.1"})
    try:
        with provider.fetch(request, provider.PAL, timeout=45) as response:
            features = provider.catalogue(response).get("features", [])
    except HTTPError as exc:
        raise ProcessorError("ATMOSPHERE_CATALOGUE_UNAVAILABLE",
                             "Atmospheric catalogue returned HTTP {}".format(exc.code), True) from None
    except Exception:
        raise ProcessorError("ATMOSPHERE_CATALOGUE_UNAVAILABLE", "Atmospheric catalogue is unavailable", True) from None
    for feature in features:
        asset = feature.get("assets", {}).get("product", {})
        href = asset.get("href", "")
        size = int(asset.get("file:size", 0) or 0)
        if href.startswith("https://") and 0 < size <= MAX_PRODUCT_BYTES:
            return {"id": feature.get("id"), "observed_at": feature.get("properties", {}).get("start_datetime"),
                    "orbit": feature.get("properties", {}).get("s5p:orbit"), "href": href, "size": size}
    raise ProcessorError("ATMOSPHERE_OBSERVATION_UNAVAILABLE", "No bounded AOT product covers the requested date and AOI", True)


def _download(item: dict, path: Path) -> tuple[int, str]:
    request = Request(item["href"], headers={"User-Agent": "CivicLens-Atmosphere/0.1"})
    digest = hashlib.sha256()
    count = 0
    try:
        with provider.fetch(request, provider.PAL, timeout=90, redirects=2) as response, path.open("wb") as out:
            if response.status != 200:
                raise ProcessorError("ATMOSPHERE_DOWNLOAD_FAILED", "Atmospheric product download failed", True)
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                count += len(block)
                if count > item["size"] or count > MAX_PRODUCT_BYTES:
                    raise ProcessorError("ATMOSPHERE_PRODUCT_TOO_LARGE", "Atmospheric product exceeds configured size")
                digest.update(block)
                out.write(block)
    except ProcessorError:
        raise
    except Exception:
        path.unlink(missing_ok=True)
        raise ProcessorError("ATMOSPHERE_DOWNLOAD_FAILED", "Atmospheric product download failed", True) from None
    if count != item["size"]:
        path.unlink(missing_ok=True)
        raise ProcessorError("ATMOSPHERE_PRODUCT_INCOMPLETE", "Downloaded product did not match catalogue size", True)
    return count, digest.hexdigest()


def _hotspot_geometry_geojson(path: Path) -> str | None:
    """Return one WGS84 geometry for the regional finding, or None when no cells qualify."""
    from shapely.geometry import mapping, shape
    from shapely.ops import unary_union

    collection = json.loads(path.read_text())
    geometries = [shape(feature["geometry"]) for feature in collection.get("features", [])
                  if feature.get("geometry")]
    if not geometries:
        return None
    geometry = unary_union(geometries)
    if geometry.is_empty or not geometry.is_valid:
        raise ProcessorError("ATMOSPHERE_GEOMETRY_INVALID", "Generated hotspot geometry is invalid")
    return json.dumps(mapping(geometry), allow_nan=False, separators=(",", ":"))


async def process_atmosphere(req, context, store):
    params = req.parameters
    bbox, observation_date, comparison_date, geometry = validate_parameters(params)
    dates = sorted({observation_date, comparison_date} if comparison_date else {observation_date})
    sources = []
    results = []
    with tempfile.TemporaryDirectory(prefix="civiclens-atmosphere-") as temp:
        root = Path(temp)
        for day in dates:
            context.check_cancelled()
            item = _search(day, bbox)
            product = root / (item["id"] + ".nc")
            size, digest = _download(item, product)
            source = read_granule(product, item["id"], item["observed_at"])
            analysis = summarize(source, bbox, geometry)
            sources.append({"granule": source, "analysis": analysis, "item": item,
                            "bytes": size, "sha256": digest})
        sources.sort(key=lambda x: x["granule"].observed_at)
        baseline = sources[-2] if len(sources) == 2 else None
        current = sources[-1]
        written = write_outputs(current["granule"], current["analysis"], root / "outputs",
                                baseline["granule"] if baseline else None,
                                baseline["analysis"] if baseline else None, bbox, geometry)
        hotspot_geometry = _hotspot_geometry_geojson(Path(written["files"][0]).parent / "relative-aerosol-hotspots.geojson")
        refs = []
        for name in Path(written["files"][0]).parent.iterdir():
            if not name.is_file():
                continue
            context.check_cancelled()
            media = "image/png" if name.suffix == ".png" else (
                "application/geo+json" if name.suffix == ".geojson" else (
                    "image/tiff" if name.suffix == ".tif" else "application/json"))
            ref = store.put("scoped/atmosphere/{}/{}".format(req.job_id, name.name),
                            name.read_bytes(), media,
                            "atmosphere-" + hashlib.sha256((req.execution_id + name.name).encode()).hexdigest()[:32])
            refs.append(ref.model_dump())
    total_bytes = sum(x["bytes"] for x in sources)
    result = written["analysis"]
    result["source_downloads"] = [{"scene_id": x["granule"].scene_id,
                                   "observed_at": x["granule"].observed_at,
                                   "orbit": x["item"]["orbit"], "bytes": x["bytes"],
                                   "sha256": x["sha256"]} for x in sources]
    result["source_transfer_bytes"] = total_bytes
    finding = {"findingType": "regional_aerosol_optical_thickness",
                         "status": "exploratory", "properties": result,
                         "geometryGeoJson": hotspot_geometry,
                         "validCoverage": result["statistics"]["coverage_fraction"],
                         "uncertainty": result["uncertainty"], "algorithmId": "civiclens.s5p-aot-regional",
                         "algorithmVersion": "0.1.0",
                         "evidence": [{"kind": "source-observation", "sourceProvider": "S5P-PAL",
                                       "sourceId": x["granule"].scene_id,
                                       "observedAt": x["granule"].observed_at,
                                       "licenseId": "TERMS_REVIEW_REQUIRED",
                                       "attribution": "Modified Copernicus Sentinel data; AOT processor maintained by KNMI",
                                       "details": {"collection": "L2__AER_OT", "productVersion": "02.03.00",
                                                   "sha256": x["sha256"]}} for x in sources]
                         + [{"kind": "analysis-artifact", "artifactId": x["artifact_id"],
                             "artifactKey": x["key"], "sha256": x["sha256"], "mediaType": x["media_type"]}
                            for x in refs]}
    return {"output_artifacts": refs, "finding": finding, "analysis": result}


def register_atmosphere_processors(registry, store):
    """Explicit registration hook; the integration owner calls this from processor/app/main.py."""
    registry.register("atmosphere", "analysis",
                      lambda req, context: process_atmosphere(req, context, store))
