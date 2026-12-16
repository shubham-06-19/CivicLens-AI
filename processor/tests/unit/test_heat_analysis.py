import json
from datetime import date
import numpy as np
import pytest
import rasterio
from affine import Affine
from pyproj import Transformer
from shapely.geometry import Polygon, mapping
from app.domains.heat.analysis import (analyze_rasters, calculate_ndvi,
    kelvin_to_celsius, landsat_qa_valid, percentile_mask)
from app.domains.heat.request import validate_heat_parameters

def test_temperature_conversion_does_not_reapply_product_scale():
    values=kelvin_to_celsius(np.array([303.15, 300.0],dtype=np.float32),np.array([True,False]))
    assert values[0] == pytest.approx(30.0,abs=1e-5)
    assert np.isnan(values[1])

def test_landsat_cloud_and_snow_bits_are_invalid():
    qa=np.array([0,1<<3,1<<5,1<<7],dtype=np.uint16)
    assert landsat_qa_valid(qa).tolist()==[True,False,False,True]

def test_ndvi_uses_offset_and_rejects_zero_or_negative_reflectance():
    ndvi,valid=calculate_ndvi(np.array([[5000,1000]],dtype=np.uint16),np.array([[9000,1000]],dtype=np.uint16),np.ones((1,2),bool))
    assert valid.tolist()==[[True,False]]
    assert ndvi[0,0] == pytest.approx((0.8-0.4)/(0.8+0.4),abs=1e-6)
    assert np.isnan(ndvi[0,1])

def test_percentile_mask_is_explicitly_relative():
    threshold,mask=percentile_mask(np.array([[1,2,3,4]],dtype=np.float32),np.ones((1,4),bool),75,high=True)
    assert threshold==pytest.approx(3.25)
    assert mask.tolist()==[[False,False,False,True]]

def test_heat_request_requires_ordered_dates_and_polygon():
    aoi={"type":"Polygon","coordinates":[[[72.89,19.11],[72.93,19.11],[72.93,19.15],[72.89,19.15],[72.89,19.11]]]}
    with pytest.raises(ValueError):validate_heat_parameters({"startDate":"2025-03-02","endDate":"2025-03-01","aoiGeoJson":aoi})
    with pytest.raises(ValueError):validate_heat_parameters({"startDate":"2025-03-01","endDate":"2025-03-02"})

def _write(path,array,transform,crs="EPSG:32643",nodata=0):
    profile={"driver":"GTiff","height":array.shape[0],"width":array.shape[1],"count":1,"dtype":array.dtype,"crs":crs,"transform":transform,"nodata":nodata}
    with rasterio.open(path,"w",**profile) as dst:dst.write(array,1)

def test_real_workflow_contract_on_small_raster_fixture(tmp_path):
    transform=Affine(30,0,278535,0,-30,2117655)
    temperature=np.array([[303.15,304.15],[305.15,306.15]],dtype=np.float32)
    uncertainty=np.ones((2,2),dtype=np.float32)
    qa=np.array([[0,0],[1<<3,1<<7]],dtype=np.uint16)
    red=np.full((2,2),5000,dtype=np.uint16);nir=np.array([[9000,7000],[9000,9000]],dtype=np.uint16)
    scl=np.full((2,2),4,dtype=np.uint8)
    files={}
    for key,array,nodata in [("temp",temperature,-9999),("unc",uncertainty,-9999),("qa",qa,65535),("red",red,0),("nir",nir,0),("scl",scl,0)]:
        path=tmp_path/(key+".tif");_write(path,array,transform,nodata=nodata);files[key]=path
    transformer=Transformer.from_crs("EPSG:32643","EPSG:4326",always_xy=True)
    corners=[transformer.transform(278535,2117655),transformer.transform(278595,2117655),transformer.transform(278595,2117595),transformer.transform(278535,2117595)]
    aoi=mapping(Polygon(corners))
    summary=analyze_rasters(temperature_path=files["temp"],uncertainty_path=files["unc"],qa_path=files["qa"],red_path=files["red"],nir_path=files["nir"],scl_path=files["scl"],output_dir=tmp_path/"out",thermal_metadata={"scene_id":"L8-test","observation_datetime":"2025-03-09T05:00:00Z"},vegetation_metadata={"scene_id":"S2-test","observation_datetime":"2025-03-12T05:00:00Z","assets":{"red":{"scale":.0001,"offset":-.1},"nir":{"scale":.0001,"offset":-.1}}},aoi_geojson=aoi)
    assert summary["status"]=="EXPLORATORY_ONLY"
    assert summary["landsat"]["quality"]["valid_pixels"]==3
    assert summary["sentinel2"]["date_difference_days"]==3
    assert summary["hot_low_vegetation_overlap"]["descriptive_only"] is True
    assert json.loads((tmp_path/"out"/"analysis.json").read_text())["health_risk_validated"] is False
    assert (tmp_path/"out"/"temperature-celsius.tif").is_file()
    assert (tmp_path/"out"/"hot-low-vegetation.geojson").is_file()
