import json

import numpy as np
import pytest
from affine import Affine

from app.domains.water.analysis import (
    UNKNOWN, WATER, analyze_arrays, align_categorical, calculate_ndwi,
    classify_changes, comparison_metrics, make_valid_mask, pixel_area,
    reflectance, segment,
)


def test_reflectance_scale_and_offset_are_applied_once():
    assert reflectance(np.array([2000], dtype=np.uint16), .0001, -.1)[0] == pytest.approx(.1, abs=1e-7)


def test_ndwi_formula_and_zero_denominator_leave_invalid_unknown():
    green=np.array([[.3,.0]],dtype=np.float32); nir=np.array([[.1,.0]],dtype=np.float32)
    ndwi,valid=calculate_ndwi(green,nir,np.array([[True,True]]))
    assert ndwi[0,0] == pytest.approx(.5)
    assert valid.tolist() == [[True,False]]
    assert np.isnan(ndwi[0,1])


def test_ndwi_excludes_negative_corrected_reflectance_without_clipping():
    green=np.array([[.2,-.01,0.0]],dtype=np.float32)
    nir=np.array([[.1,.02,0.0]],dtype=np.float32)
    ndwi,valid=calculate_ndwi(green,nir,np.ones_like(green,dtype=bool))
    assert valid.tolist()==[[True,False,False]]
    assert ndwi[0,0] == pytest.approx(1/3,abs=1e-7)
    assert np.isnan(ndwi[0,1]) and np.isnan(ndwi[0,2])
    assert np.all((-1 <= ndwi[valid]) & (ndwi[valid] <= 1))


def test_scl_and_raster_masks_exclude_cloud_invalid_and_nodata():
    scl=np.array([[2,4,5,6,3,8,11,0]],dtype=np.uint8)
    raster_mask=np.array([[255,1,1,1,1,1,1,1]],dtype=np.uint8)
    valid=make_valid_mask(raster_mask,np.ones_like(raster_mask),scl,np.ones_like(raster_mask))
    assert valid.tolist()==[[True,True,True,True,False,False,False,False]]


def test_threshold_segmentation_preserves_unknown():
    result=segment(np.array([[-.2,0,.2,np.nan]],dtype=np.float32),np.array([[True,True,True,False]]),0)
    assert result.tolist()==[[0,0,1,UNKNOWN]]


def test_pixel_area_accounts_for_rotated_affine():
    assert pixel_area(Affine(10,2,0,3,-10,0)) == 106


def test_change_classes_and_area_conservation():
    older=np.array([[0,1,0,1,UNKNOWN]],dtype=np.uint8)
    newer=np.array([[0,1,1,0,0]],dtype=np.uint8)
    change,common=classify_changes(older,newer)
    assert change.tolist()==[[0,1,2,3,UNKNOWN]]
    assert common.sum()==4
    metrics=comparison_metrics(older,newer,Affine(10,0,0,0,-10,0))
    assert metrics['earlier_water_area_m2']==200
    assert metrics['later_water_area_m2']==200
    assert metrics['expansion_area_m2']==100
    assert metrics['depletion_area_m2']==100
    assert metrics['conservation_identity_valid'] is True


def test_no_common_observation_fails_explicitly():
    with pytest.raises(ValueError,match='no common valid'):
        comparison_metrics(np.full((2,2),UNKNOWN,dtype=np.uint8),np.full((2,2),UNKNOWN,dtype=np.uint8),Affine(10,0,0,0,-10,0))


def test_categorical_alignment_keeps_unknown_nodata():
    source=np.array([[0,1],[UNKNOWN,1]],dtype=np.uint8)
    profile={"height":2,"width":2,"transform":Affine(10,0,0,0,-10,20),"crs":"EPSG:32643"}
    shifted={**profile,"transform":Affine(10,0,0,0,-10,20)}
    result=align_categorical(source,profile,shifted)
    assert result.tolist()==source.tolist()


def test_small_analysis_writes_valid_machine_readable_artifacts(tmp_path):
    shape=(4,4); green=np.full(shape,3000,dtype=np.uint16); nir=np.full(shape,1000,dtype=np.uint16)
    scl=np.full(shape,6,dtype=np.uint8); masks=np.full(shape,255,dtype=np.uint8)
    profile={"driver":"GTiff","height":4,"width":4,"count":1,"dtype":"uint16","crs":"EPSG:32643","transform":Affine(10,0,278000,0,-10,2117000),"nodata":0}
    summary=analyze_arrays(green,nir,scl,masks,masks,masks,profile,.0001,-.1,.0001,-.1,
                           {"scene_id":"fixture","datetime":"2025-03-12T00:00:00Z"},tmp_path)
    assert summary['water_pixels']==16
    assert summary['valid_pixels']+summary['invalid_pixels']==16
    for name in ('ndwi.tif','water-mask.tif','water-extent.geojson','water-nonwater.geojson','water-unknown.geojson','water-analysis.json','threshold-sensitivity.json','water-preview.png'):
        assert (tmp_path/name).is_file()
    assert json.loads((tmp_path/'water-analysis.json').read_text())['threshold_is_exploratory'] is True
    assert np.isfinite(np.array(list(summary['threshold_sensitivity'].values())[0]['water_area_m2']))


def test_comparison_exports_stable_expansion_depletion_and_unknown_geojson(tmp_path):
    from app.domains.water.analysis import compare_masks
    older=np.array([[0,1,0,1,UNKNOWN]],dtype=np.uint8)
    newer=np.array([[0,1,1,0,0]],dtype=np.uint8)
    profile={"height":1,"width":5,"count":1,"dtype":"uint8","crs":"EPSG:32643","transform":Affine(10,0,278000,0,-10,2117000)}
    compare_masks(older,newer,profile,[{"scene_id":"a","datetime":"2025-03-12"},{"scene_id":"b","datetime":"2025-03-22"}],tmp_path)
    for name in ('water-stable.geojson','water-stable-nonwater.geojson','water-expansion.geojson','water-depletion.geojson','water-change-unknown.geojson'):
        content=json.loads((tmp_path/name).read_text())
        assert content['crs']['properties']['name']=='EPSG:4326'
        assert content['type']=='FeatureCollection'
