#!/usr/bin/env python3
"""Read only red, NIR and SCL AOI windows for the selected Sentinel-2 scene."""
import json
import time
from pathlib import Path

import numpy as np
import rasterio
from pystac_client import Client
from rasterio.windows import from_bounds, transform as window_transform
from rasterio.warp import transform_bounds

CATALOGUE = Path('experiments/satellite/output/catalogue-results.json')
SCENE_ID = 'S2C_43QBB_20250312_0_L2A'
AOI = [72.895, 19.115, 72.925, 19.140]
OUTPUT = Path('experiments/satellite/output/heat/vegetation')


def acquire(output=OUTPUT):
    started = time.monotonic()
    doc = json.loads(CATALOGUE.read_text())
    scene = next(s for s in doc['scenes'] if s['scene_id'] == SCENE_ID)
    client = Client.open(doc['endpoint'], timeout=30)
    item = client.get_collection(doc['collection']).get_item(SCENE_ID)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    info = {'scene_id': SCENE_ID, 'observation_datetime': scene['observation_datetime'],
            'aoi_bbox_epsg4326': AOI, 'assets': {},
            'reflectance_conversion': 'physical reflectance = stored DN * 0.0001 - 0.1; conversion applied only during analysis',
            'source_href_persisted': False}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif,.tiff'):
        for name in ('red', 'nir', 'scl'):
            asset = item.assets[name]
            with rasterio.open(asset.href) as src:
                bounds = transform_bounds('EPSG:4326', src.crs, *AOI, densify_pts=21)
                window = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
                window = window.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
                if window.width <= 0 or window.height <= 0:
                    raise ValueError(f'{name} AOI window is empty')
                values = src.read(1, window=window, masked=False)
                masks = src.read_masks(1, window=window)
                profile = src.profile.copy()
                profile.update(width=int(window.width), height=int(window.height),
                               transform=window_transform(window, src.transform), tiled=False,
                               compress='deflate')
                path = output / f'{name}.tif'
                with rasterio.open(path, 'w', **profile) as dst:
                    dst.write(values, 1)
                    dst.write_mask(masks)
                    dst.update_tags(asset_key=name,
                                    source_scale='0.0001' if name != 'scl' else 'not_applicable',
                                    source_offset='-0.1' if name != 'scl' else 'not_applicable',
                                    scale_applied='false')
                bands = asset.extra_fields.get('raster:bands', [{}])[0]
                info['assets'][name] = {
                    'asset_key': name, 'band': {'red': 'B04', 'nir': 'B08', 'scl': 'SCL'}[name],
                    'width': int(window.width), 'height': int(window.height),
                    'crs': str(src.crs), 'transform': list(window_transform(window, src.transform)),
                    'resolution_m': list(src.res), 'dtype': src.dtypes[0], 'nodata': src.nodata,
                    'scale': bands.get('scale'), 'offset': bands.get('offset'),
                    'file': path.name, 'file_bytes': path.stat().st_size,
                }
    info['execution_seconds'] = round(time.monotonic() - started, 3)
    (output / 'metadata.json').write_text(json.dumps(info, indent=2, allow_nan=False) + '\n')
    return info

if __name__ == '__main__':
    print(json.dumps(acquire(), indent=2, allow_nan=False))
