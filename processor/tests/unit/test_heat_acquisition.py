from app.domains.heat.acquisition import choose_landsat, choose_sentinel

def item(id,dt,keys,props=None):
    return {"id":id,"properties":{"datetime":dt,**(props or {})},"assets":{k:{"href":"https://example.invalid/"+k} for k in keys}}

def test_landsat_selection_requires_level_two_surface_temperature_and_quality_assets():
    items=[item("LC08_L1TP_x","2025-03-10T00:00:00Z",["lwir11","qa_pixel","qa"],{"landsat:correction":"L1TP"}),item("LC08_L2SP_y","2025-03-09T00:00:00Z",["lwir11","qa_pixel","qa"],{"landsat:correction":"L2SP","eo:cloud_cover":2})]
    assert choose_landsat(items,"2025-03-11")["id"]=="LC08_L2SP_y"

def test_sentinel_selection_requires_red_nir_and_classification_assets():
    selected=choose_sentinel([item("S2","2025-03-12T00:00:00Z",["red","nir","scl"])],"2025-03-09")
    assert selected["id"]=="S2"
