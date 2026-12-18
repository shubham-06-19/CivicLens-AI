#!/bin/sh
# Export an explicit committed tree; unrelated working changes are never included.
set -eu
cd "$(dirname "$0")/../.."
commit=$(git rev-parse "${2:-HEAD}^{commit}")
output=${1:-outputs/release/civiclens-source-$commit.tar.gz}
mkdir -p "$(dirname "$output")"
case "$output" in /*) ;; *) output="$PWD/$output" ;; esac
test ! -e "$output" || { echo 'Archive exists; choose a new filename.' >&2; exit 1; }
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT HUP INT TERM
git archive --format=tar "$commit" > "$temp/source.tar"
gzip -n < "$temp/source.tar" > "$output"
python3 - "$output" "$commit" <<'PY'
import hashlib,json,sys,tarfile
from pathlib import Path
path=Path(sys.argv[1])
with tarfile.open(path) as archive:
    names=archive.getnames()
    for name in names:
        parts=Path(name).parts
        if any(x in parts for x in ('.git','work','node_modules','.venv','.venv-vision','.venv-model-setup','outputs','target','__pycache__')) or (Path(name).name.startswith('.env') and Path(name).name != '.env.example') or name.endswith(('.gguf','.safetensors','.sqlite','.sqlite3','.db','.tif','.nc','.pem','.key','.p12','.pth','.pt')):
            raise SystemExit('Excluded archive member: '+name)
    for name in ('README.md','scripts/release/load-demo.py','docs/release/DEMO-GUIDE.md','docs/release/INSTALLATION.md'):
        if name not in names: raise SystemExit('Missing archive member: '+name)
digest=hashlib.sha256(path.read_bytes()).hexdigest()
path.with_name(path.name+'.sha256').write_text(digest+'  '+path.name+'\n')
path.with_name(path.name+'.json').write_text(json.dumps({'sourceCommit':sys.argv[2],'bytes':path.stat().st_size,'sha256':digest,'members':len(names)},indent=2)+'\n')
print(json.dumps({'archive':str(path),'sourceCommit':sys.argv[2],'bytes':path.stat().st_size,'sha256':digest,'members':len(names)}))
PY
