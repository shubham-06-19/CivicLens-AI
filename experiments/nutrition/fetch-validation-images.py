"""Retrieve only the attributed examples in the manifest and verify their recorded hashes."""
import hashlib
import json
import urllib.request
from pathlib import Path

root=Path(__file__).resolve().parent
output=root/'output'
output.mkdir(exist_ok=True)
for item in json.loads((root/'source-manifest.json').read_text())['validation_images']:
    name=item['file']
    digest=hashlib.md5(name.encode()).hexdigest()
    url=f'https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{name}'
    request=urllib.request.Request(url,headers={'User-Agent':'CivicLensResearch/0.1 (open source feasibility)'})
    with urllib.request.urlopen(request,timeout=30) as response:
        data=response.read(5_000_001)
    if len(data)>5_000_000 or hashlib.sha256(data).hexdigest()!=item['sha256']:
        raise RuntimeError('Validation image size or checksum did not match the manifest')
    (output/name).write_bytes(data)
    print(name,'verified')
