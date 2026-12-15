"""Run the offline Nutrition image workflow on locally downloaded, attributed examples."""
import json
import time
from pathlib import Path
from app.domains.nutrition.vision import DINOv2Encoder, analyze_image

root=Path(__file__).resolve().parent
manifest=json.loads((root/'source-manifest.json').read_text())
start=time.monotonic()
encoder=DINOv2Encoder()
initialized=time.monotonic()-start
results=[]
for item in manifest['validation_images']:
    data=(root/'output'/item['file']).read_bytes()
    result=analyze_image(data,encoder)
    result.pop('embedding')
    results.append({'source':item['source'],'author':item['author'],'license':item['license'],**result})
report={'model_initialization_seconds':round(initialized,3),'total_seconds':round(time.monotonic()-start,3),'results':results,
        'domain_classification':'DOMAIN_CLASSIFICATION_NOT_VALIDATED'}
(root/'output'/'validation.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
print(json.dumps(report,indent=2,allow_nan=False))
