#!/usr/bin/env python3
"""Metadata-only search for a compatible Sentinel-1 RTC flood scene pair."""
import json
from pathlib import Path
from urllib.parse import urlparse
from pystac_client import Client

ENDPOINT = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLLECTION = "sentinel-1-rtc"
BBOX = [76.55, 9.25, 76.62, 9.31]
OUTPUT = Path("experiments/satellite/output/flood/catalogue-results.json")


def scene(item):
    p = item.properties
    return {"id": item.id, "datetime": p.get("datetime"), "bbox": item.bbox,
      "polarizations": p.get("sar:polarizations"), "relative_orbit": p.get("sat:relative_orbit"),
      "orbit_direction": p.get("sat:orbit_state"), "mode": p.get("sar:instrument_mode"),
      "product_type": p.get("sar:product_type"), "frequency_band": p.get("sar:frequency_band"),
      "assets": {k: {"type": v.media_type, "roles": v.roles,
                     "raster_bands": v.extra_fields.get("raster:bands"),
                     "href_host": urlparse(v.href).hostname} for k,v in item.assets.items()},
      "asset_keys": sorted(item.assets)}


def main():
    client=Client.open(ENDPOINT,timeout=30)
    windows={"baseline":"2018-08-01T00:00:00Z/2018-08-14T23:59:59Z",
             "event":"2018-08-15T00:00:00Z/2018-08-25T23:59:59Z"}
    result={"provider":"Microsoft Planetary Computer","endpoint":ENDPOINT,"collection":COLLECTION,
            "event":"Kerala August 2018 floods","bbox_west_south_east_north":BBOX,
            "access":"Anonymous STAC catalogue access succeeded; no asset was opened or downloaded.","windows":{},"assessment":"BLOCKED"}
    for label,interval in windows.items():
        items=list(client.search(collections=[COLLECTION],bbox=BBOX,datetime=interval,limit=100).items())
        result["windows"][label]={"datetime":interval,"items":[scene(i) for i in items]}
    base=result["windows"]["baseline"]["items"]
    events=result["windows"]["event"]["items"]
    pairs=[(a,b) for a in base for b in events if a["relative_orbit"]==b["relative_orbit"] and a["orbit_direction"]==b["orbit_direction"] and a["mode"]==b["mode"] and set(a["polarizations"] or [])==set(b["polarizations"] or [])]
    if pairs:
        a,b=pairs[0];result["selected_pair"]={"baseline":a,"event":b};result["assessment"]="PAIR_METADATA_COMPATIBLE"
    result["reference_dataset"]={"name":"Kerala State Disaster Management Authority, Satellite-based assessment of the August 2018 flood in parts of Kerala, India",
      "url":"https://sdma.kerala.gov.in/wp-content/uploads/2020/08/Satellite-based-assessment-of-the-August-2018-flood-in-parts-of-Kerala-India.pdf",
      "date":"2018-08-21 Sentinel-1A flood map described in report","license":"No explicit reuse license verified; report is a documented reference, not a downloadable raster mask.",
      "overlap":"The report concerns Kerala study areas; overlap with this exact 5 km AOI has not been spatially verified."}
    OUTPUT.parent.mkdir(parents=True,exist_ok=True);OUTPUT.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"provider":result["provider"],"collection":COLLECTION,"assessment":result["assessment"],
      "baseline_count":len(base),"event_count":len(events),"pair":result.get("selected_pair"),
      "reference_dataset":result["reference_dataset"],"output":str(OUTPUT)},indent=2))


if __name__=="__main__": main()
