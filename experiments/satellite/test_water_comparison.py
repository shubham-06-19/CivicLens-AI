import numpy as np
import pytest
import rasterio
from affine import Affine

from water_comparison import (UNKNOWN, STABLE_NONWATER, STABLE_WATER, EXPANSION, DEPLETION,
                              classify_changes, comparison_metrics, pixel_area, compare)


def test_five_change_classes_common_mask_and_unknown():
    older=np.array([[0,1,0,1,255]],dtype="uint8")
    newer=np.array([[0,1,1,0,0]],dtype="uint8")
    result, common=classify_changes(older,newer)
    assert result.tolist()==[[STABLE_NONWATER,STABLE_WATER,EXPANSION,DEPLETION,UNKNOWN]]
    assert common.tolist()==[[True,True,True,True,False]]


def test_shape_mismatch_rejected():
    with pytest.raises(ValueError): classify_changes(np.zeros((2,2),dtype='uint8'),np.zeros((1,2),dtype='uint8'))


def test_pixel_area_and_conservation():
    old=np.array([[0,1,1,255]],dtype='uint8');new=np.array([[1,1,0,1]],dtype='uint8')
    metrics=comparison_metrics(old,new,Affine(10,0,0,0,-10,0))[2]
    assert metrics['pixel_area_m2']==100
    assert metrics['net_change_m2']==metrics['expansion_area_m2']-metrics['depletion_area_m2']


def test_zero_baseline_and_empty_common_area():
    old=np.array([[0,0]],dtype='uint8');new=np.array([[1,0]],dtype='uint8')
    metrics=comparison_metrics(old,new,Affine(10,0,0,0,-10,0))[2]
    assert metrics['earlier_water_area_m2']==0
    assert metrics['percentage_change'] is None
    with pytest.raises(ValueError): comparison_metrics(np.array([[255]],dtype='uint8'),np.array([[255]],dtype='uint8'),Affine.identity())


def test_real_comparison_chronological_and_conserving():
    path='experiments/satellite/output/historical/comparison/historical-comparison.json'
    import json
    result=json.load(open(path))
    assert result['observation_a']['datetime'] < result['observation_b']['datetime']
    assert result['conservation_identity_valid']
    assert result['net_change_m2']==result['expansion_area_m2']-result['depletion_area_m2']
