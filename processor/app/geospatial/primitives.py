"""Small reusable geospatial helpers; optional imports fail explicitly."""
from dataclasses import dataclass

def validate_aoi(geojson: dict):
    try:
        from shapely.geometry import shape
        geom=shape(geojson)
    except ImportError as exc: raise RuntimeError("Shapely is required for AOI validation") from exc
    if geom.geom_type not in ("Polygon","MultiPolygon") or geom.is_empty or not geom.is_valid:
        raise ValueError("AOI must be a valid non-empty polygon")
    if geom.bounds[0] < -180 or geom.bounds[2] > 180 or geom.bounds[1] < -90 or geom.bounds[3] > 90:
        raise ValueError("AOI coordinates must be WGS84 longitude/latitude")
    return geom

@dataclass(frozen=True)
class RasterMetadata:
    width:int; height:int; crs:str; transform:tuple; nodata:float|int|None; dtype:str

def aligned(a: RasterMetadata,b: RasterMetadata, tolerance=1e-9)->bool:
    return (a.width==b.width and a.height==b.height and a.crs==b.crs and
            len(a.transform)==len(b.transform) and all(abs(x-y)<=tolerance for x,y in zip(a.transform,b.transform)))

def pixel_area(transform, crs):
    if not crs: raise ValueError("CRS is required for pixel area")
    try:
        from pyproj import CRS
        parsed=CRS.from_user_input(crs)
    except ImportError as exc: raise RuntimeError("PyProj is required for pixel area") from exc
    if not parsed.is_projected: raise ValueError("pixel area requires a projected CRS")
    return abs(transform[0]*transform[4]-transform[1]*transform[3])
