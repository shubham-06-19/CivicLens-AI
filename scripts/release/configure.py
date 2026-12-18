"""Validate local release ports and append missing local credentials safely."""
import os
from pathlib import Path
import platform
import secrets
import socket
import subprocess
import sys


def configure(root, env):
    if platform.machine().lower() not in ('arm64', 'aarch64', 'x86_64', 'amd64'):
        raise ValueError('Supported hosts are ARM64 or x86-64; PostGIS requires AMD64 emulation on ARM64')
    ports = [int(os.environ.get(k, d)) for k, d in [('CIVICLENS_APP_PORT', '5173'), ('CIVICLENS_OIDC_PORT', '8180')]]
    if len(set(ports)) != 2 or any(p < 1024 or p > 65535 for p in ports):
        raise ValueError('Choose two different unprivileged ports between 1024 and 65535')
    project = os.environ.get('COMPOSE_PROJECT_NAME', 'civiclens')
    ids = subprocess.check_output(['docker', 'ps', '-q', '--filter', 'label=com.docker.compose.project=' + project], text=True).split()
    bindings = ''.join(subprocess.check_output(['docker', 'port', i], text=True) for i in ids)
    for port in ports:
        with socket.socket() as sock:
            try:
                sock.bind(('127.0.0.1', port))
            except OSError:
                if '127.0.0.1:' + str(port) + '\n' not in bindings:
                    raise ValueError('Port ' + str(port) + ' is occupied outside the selected Compose project; choose alternate ports')
    original = env.read_text() if env.exists() else ''
    lines = original.splitlines()
    values = {}
    for line in lines:
        if '=' in line and not line.lstrip().startswith('#'):
            k, v = line.split('=', 1)
            if k.strip() in values:
                raise ValueError('Duplicate environment key: ' + k.strip() + '; resolve locally without discarding credentials')
            values[k.strip()] = v.strip().strip('"\'')
    required = ('DATABASE_PASSWORD', 'KEYCLOAK_ADMIN_PASSWORD', 'PROCESSOR_CLIENT_SECRET', 'PROCESSOR_CALLBACK_SECRET',
                'NUTRITION_SUBMISSION_KEY', 'SANITATION_SUBMISSION_KEY', 'DEV_ANALYST_PASSWORD', 'DEV_VIEWER_PASSWORD')
    replacements = {k: secrets.token_hex(32) for k in required if values.get(k, '') in ('', 'generated-by-bootstrap')}
    for k, default in {'KEYCLOAK_ADMIN_USERNAME': 'admin', 'DEV_ANALYST_USERNAME': 'civiclens-analyst', 'DEV_VIEWER_USERNAME': 'civiclens-viewer'}.items():
        if not values.get(k):
            replacements[k] = default
    output = [line for line in lines if line.split('=', 1)[0].strip() not in replacements]
    output.extend(k + '=' + v for k, v in replacements.items())
    env.parent.mkdir(parents=True, exist_ok=True)
    if replacements or not env.exists():
        fd = os.open(str(env) + '.tmp', os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write('\n'.join(output) + '\n')
        os.replace(str(env) + '.tmp', env)
    os.chmod(env, 0o600)
    (root / 'experiments/vision/output/roads').mkdir(parents=True, exist_ok=True)
    print('Host ' + platform.machine() + '; PostGIS platform linux/amd64. Credentials preserved or generated locally.')


if __name__ == '__main__':
    try:
        configure(Path(sys.argv[1]), Path(sys.argv[2]))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit('Setup failed: ' + str(exc))
