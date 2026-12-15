import io
import numpy as np
import pytest
from PIL import Image
from app.domains.nutrition.vision import analyze_image, inspect_image, quality


def image_bytes(color=(100, 120, 80), size=(64, 64)):
    data=io.BytesIO()
    Image.new('RGB',size,color).save(data,format='PNG')
    return data.getvalue()


def test_quality_abstains_and_preserves_no_food_prediction():
    result=analyze_image(image_bytes())
    assert result['recognition_status']=='HUMAN_REVIEW_REQUIRED'
    assert result['visible_candidates']==[] and result['recognition_confidence'] is None
    assert result['quality']['status']=='REVIEW'
    assert result['embedding_model']['status']=='UNAVAILABLE'
    assert len(result['phash'])==16


def test_invalid_images_rejected():
    for data in (b'',b'not an image',image_bytes(size=(10,10))):
        with pytest.raises(ValueError): inspect_image(data)


def test_embedding_validation_and_repeatable_hash():
    class Encoder:
        def __init__(self,vector): self.vector=vector
        def embed(self,image): return self.vector
    vector=np.zeros(384,dtype=np.float32);vector[0]=1
    data=image_bytes()
    a=analyze_image(data,Encoder(vector));b=analyze_image(data,Encoder(vector))
    assert a['image_sha256']==b['image_sha256'] and a['phash']==b['phash']
    assert len(a['embedding'])==384 and a['embedding_model']['status']=='VERIFIED'
    for bad in (np.zeros(384),np.ones(12),np.full(384,np.nan)):
        with pytest.raises(ValueError): analyze_image(data,Encoder(bad))


def test_quality_flags_dark_image():
    assert 'extreme_brightness' in quality(Image.new('RGB',(64,64),'black'))['reasons']
