"""Bounded current-contract diagnostic, independent of cached scientific inputs."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import secrets

spec = importlib.util.spec_from_file_location('release_demo', Path(__file__).with_name('load-demo.py'))
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--app-url', required=True)
    parser.add_argument('--issuer', required=True)
    parser.add_argument('--env-file', type=Path, required=True)
    args = parser.parse_args()
    demo.api.FRONTEND = demo.local_url(args.app_url)
    demo.auth.ISSUER = demo.local_url(args.issuer)
    env = demo.read_env(args.env_file)
    analyst, _ = demo.auth.token(env['DEV_ANALYST_USERNAME'], env['DEV_ANALYST_PASSWORD'])
    viewer, _ = demo.auth.token(env['DEV_VIEWER_USERNAME'], env['DEV_VIEWER_PASSWORD'])
    api, flow = demo.api, demo.workflow
    flow.call('', '/jobs/not-a-job', expected=401)
    area = flow.call(analyst, '/areas', {'name': 'Release diagnostic — not scientific evidence', 'geometry': api.polygon(72.90, 19.12, 72.901, 19.121)})
    body = {'areaId': area['id'], 'parameterVersion': 'diagnostic-v1', 'parameters': {'purpose': 'release-verification'}}
    key = 'release-' + secrets.token_hex(12)
    job = flow.call(analyst, '/diagnostics/analyses', body, key, expected=202)
    replay = flow.call(analyst, '/diagnostics/analyses', body, key, expected=202)
    if replay['jobId'] != job['jobId']:
        raise RuntimeError('Diagnostic submission idempotency failed')
    flow.batch.wait_job(analyst, job['jobId'])
    features = flow.call(analyst, '/areas/' + area['id'] + '/findings')['features']
    if not features:
        raise RuntimeError('Diagnostic finding missing')
    artifacts = 0
    for feature in features:
        finding = flow.call(analyst, '/findings/' + feature['id'])
        for ref in finding['provenance']:
            evidence = flow.call(analyst, '/evidence/' + ref['evidenceId'])
            if evidence.get('artifactId'):
                path = '/artifacts/' + evidence['artifactId'] + '/content'
                flow.artifact(analyst, path)
                flow.call(viewer, path, expected=404)
                artifacts += 1
    if not artifacts:
        raise RuntimeError('Diagnostic artifact missing')
    print(json.dumps({'diagnostic': 'PASS', 'jobId': job['jobId'], 'artifactsChecked': artifacts,
        'idempotency': 'PASS', 'authentication': 'PASS', 'crossUserDenial': 'PASS'}))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit('Release verification failed: ' + (str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__))
