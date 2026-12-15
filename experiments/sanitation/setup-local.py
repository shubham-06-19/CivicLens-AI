"""Create isolated local secrets without displaying them. Run from any directory."""
import os
import secrets
from pathlib import Path

path=Path(__file__).resolve().parent/'.env.local'
if path.exists():
    raise SystemExit('Local environment already exists; it was left unchanged')
cache=os.environ.get('SANITATION_HF_CACHE')
if not cache or not Path(cache).is_dir():
    raise SystemExit('Set SANITATION_HF_CACHE to the existing Hugging Face cache directory')
keys=('DATABASE_PASSWORD','KEYCLOAK_ADMIN_PASSWORD','PROCESSOR_CLIENT_SECRET','PROCESSOR_CALLBACK_SECRET',
      'DEV_ANALYST_PASSWORD','DEV_VIEWER_PASSWORD','SANITATION_SUBMISSION_KEY')
with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as out:
    for key in keys: out.write(key+'='+secrets.token_urlsafe(32)+'\n')
    out.write('SANITATION_HF_CACHE='+str(Path(cache).resolve())+'\n')
print('Created isolated Sanitation environment file')
