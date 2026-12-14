"""Heat API request validation, deliberately independent of provider and framework code."""
from __future__ import annotations
from datetime import date
from typing import Any
from shapely.geometry import shape

def validate_heat_parameters(parameters: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    start, end = parameters.get("startDate"), parameters.get("endDate")
    if not isinstance(start, str) or not isinstance(end, str):
        raise ValueError("Heat analysis requires startDate and endDate")
    try:
        first, last = date.fromisoformat(start), date.fromisoformat(end)
    except ValueError:
        raise ValueError("Heat dates must use YYYY-MM-DD") from None
    if last < first or (last-first).days > 370:
        raise ValueError("Heat date range must be ordered and at most 371 days")
    aoi = parameters.get("aoiGeoJson")
    try:
        geometry = shape(aoi)
        if geometry.geom_type not in ("Polygon", "MultiPolygon") or geometry.is_empty or not geometry.is_valid:
            raise ValueError()
        xmin,ymin,xmax,ymax=geometry.bounds
        if not (-180<=xmin<=xmax<=180 and -90<=ymin<=ymax<=90): raise ValueError()
    except Exception:
        raise ValueError("Heat analysis requires a valid WGS84 Polygon or MultiPolygon AOI") from None
    for key, default in (("temperaturePercentile",90),("vegetationPercentile",25)):
        value=parameters.get(key,default)
        if not isinstance(value,(int,float)) or not 0<float(value)<100: raise ValueError(key+" must be between 0 and 100")
    uncertainty=parameters.get("maximumUncertaintyK",3)
    temporal=parameters.get("maximumTemporalOffsetDays",5)
    if not isinstance(uncertainty,(int,float)) or uncertainty<=0 or not isinstance(temporal,int) or not 0<=temporal<=30:
        raise ValueError("Heat uncertainty or temporal bounds are invalid")
    return start,end,aoi
