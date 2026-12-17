import json
from unittest.mock import patch

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_bounds

from app.core.errors import ProcessorError
from app.domains.water.acquisition import acquire_scene, search_catalogue


def response(payload):
    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self,*args): return None
        def read(self, limit): return json.dumps(payload).encode()
    return FakeResponse()


def test_catalogue_search_filters_cloud_and_requires_all_bands():
    valid={"id":"S2-real-format","properties":{"datetime":"2025-03-12T00:00:00Z","eo:cloud_cover":2},
           "assets":{"green":{"href":"g"},"nir":{"href":"n"},"scl":{"href":"s"}}}
    cloudy={**valid,"id":"cloudy","properties":{"datetime":"2025-03-13T00:00:00Z","eo:cloud_cover":50}}
    with patch('app.domains.water.acquisition.provider.fetch',return_value=response({"features":[cloudy,valid]})):
        found=search_catalogue([72.895,19.115,72.925,19.14],'2025-03-01','2025-03-31',20)
    assert [scene['id'] for scene in found]==['S2-real-format']
    assert set(found[0]['_water_assets'])=={'green','nir','scl'}


@pytest.mark.parametrize('bbox',['bad',[0,2,1,1],[0,1,0,2]])
def test_catalogue_input_validation(bbox):
    with pytest.raises(ValueError):
        search_catalogue(bbox,'2025-03-01','2025-03-31')


def test_catalogue_network_failure_is_sanitized_and_retryable():
    with patch('app.domains.water.acquisition.provider.fetch',side_effect=TimeoutError()):
        with pytest.raises(ProcessorError) as error:
            search_catalogue([72.895,19.115,72.925,19.14],'2025-03-01','2025-03-31')
    assert error.value.code=='CATALOGUE_UNAVAILABLE'
    assert error.value.retryable is True


def test_crop_reads_only_aoi_window_and_aligns_scl(tmp_path):
    bbox=[72.895,19.115,72.925,19.14]
    bounds=transform_bounds('EPSG:4326','EPSG:32643',*bbox)
    x0,y0=round(bounds[0]/10)*10-20,round(bounds[3]/10)*10+20
    width=max(4,int((bounds[2]-x0)/10)+4);height=max(4,int((y0-bounds[1])/10)+4)
    paths={}
    for name,res,dtype,value,nodata in [('green',10,'uint16',3000,0),('nir',10,'uint16',1000,0),('scl',20,'uint8',6,0)]:
        step=res;w=max(2,width//(step//10));h=max(2,height//(step//10));path=tmp_path/f'{name}.tif';paths[name]=path
        with rasterio.open(path,'w',driver='GTiff',height=h,width=w,count=1,dtype=dtype,crs='EPSG:32643',transform=from_origin(x0,y0,step,step),nodata=nodata) as ds: ds.write(np.full((h,w),value,dtype=dtype),1)
    feature={"id":"scene-fixture","properties":{"datetime":"2025-03-12T00:00:00Z","eo:cloud_cover":1},"_water_assets":{
       "green":{"href":str(paths['green']),'raster:bands':[{'scale':.0001,'offset':-.1}]},
       "nir":{"href":str(paths['nir']),'raster:bands':[{'scale':.0001,'offset':-.1}]},
       "scl":{"href":str(paths['scl']),'raster:bands':[{}]}}}
    geometry={"type":"Polygon","coordinates":[[[bbox[0],bbox[1]],[bbox[2],bbox[1]],[bbox[2],bbox[3]],[bbox[0],bbox[3]],[bbox[0],bbox[1]]]]}
    with patch("app.domains.water.acquisition.provider.remote_raster", side_effect=rasterio.open):
        acquired=acquire_scene(feature,bbox,geometry)
    assert acquired['green'].shape==acquired['nir'].shape==acquired['scl'].shape
    assert acquired['profile']['width'] < width
    assert acquired['green_mask'].sum()>0
    assert set(np.unique(acquired['scl'])).issubset({0,6})
