#!/usr/bin/env python3
"""Resumable, local-only real-photograph demonstration; no optional models required."""
import argparse
import base64
import fcntl
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import secrets
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]

def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts/testing' / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

workflow = module('demo_workflow', 'e2e-final-domains.py')
api = workflow.api
auth = module('demo_auth', 'e2e-diagnostic.py')


def local_url(value):
    parts = urllib.parse.urlsplit(value)
    if parts.scheme != 'http' or parts.hostname not in ('localhost', '127.0.0.1') or parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError('Use an HTTP loopback URL for this local development loader')
    return value.rstrip('/')


def read_env(path):
    return {k.strip(): v.strip().strip('\"\'') for line in path.read_text().splitlines()
            if '=' in line and not line.lstrip().startswith('#') for k, v in [line.split('=', 1)]}


def checked_bytes(path, digest):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError('Approved image checksum mismatch: ' + path.name)
    return content


def encoded(value):
    return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip('=')


class Loader:
    def __init__(self, args):
        self.args = args
        self.credentials = read_env(args.env_file)
        self.url = local_url(args.app_url)
        self.issuer = local_url(args.issuer or self.credentials.get('OIDC_ISSUER_URI', 'http://localhost:8180/realms/civiclens'))
        api.FRONTEND, api.ISSUER, auth.ISSUER = self.url, self.issuer, self.issuer
        self.state = json.loads(args.state.read_text()) if args.state.exists() else {
            'version': 1, 'run': secrets.token_hex(12), 'app_url': self.url, 'issuer': self.issuer}
        if (self.state['app_url'], self.state['issuer']) != (self.url, self.issuer):
            raise ValueError('State belongs to another installation; use a separate state file')
        self.save()
        self.analyst, claims = auth.token(self.credentials['DEV_ANALYST_USERNAME'], self.credentials['DEV_ANALYST_PASSWORD'])
        self.subject = claims['civiclens_subject']
        if self.state.get('subject', self.subject) != self.subject:
            raise ValueError('State belongs to another submitter')
        self.state['subject'] = self.subject
        self.viewer, _ = auth.token(self.credentials['DEV_VIEWER_USERNAME'], self.credentials['DEV_VIEWER_PASSWORD'])
        # Validate every saved resource before any new server mutation. A reset is a hard stop.
        if 'area' in self.state:
            if not any(r['id'] == self.state['area'] for r in self.get('/education/areas')):
                raise RuntimeError('Saved area is absent; database reset or access changed. Use a new state only for a genuinely fresh installation.')
        for key, endpoint in [('institution', '/nutrition/institutions'), ('facility', '/education/facilities')]:
            if key in self.state and not any(r['id'] == self.state[key] for r in self.get(endpoint)):
                raise RuntimeError('Saved ' + key + ' is absent; database reset or access changed. Do not reuse this state.')
        for receipt in self.state.get('nutrition', []):
            self.get('/nutrition/observations/' + receipt['id'])
        if 'photo' in self.state and not any(p['id'] == self.state['photo'] for p in self.get('/education/facilities/' + self.state['facility'] + '/photos')):
            raise RuntimeError('Saved photograph is absent; stop instead of creating duplicates')
        if 'education' in self.state:
            self.get('/jobs/' + self.state['education']['jobId'])
        self.artifacts = {}

    def save(self):
        temp = self.args.state.with_suffix('.tmp')
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(self.state, stream, indent=2)
        os.replace(temp, self.args.state)
        os.chmod(self.args.state, 0o600)

    def get(self, path, token=None):
        return workflow.call(token or self.analyst, path)

    def post(self, path, body=None, token=None, **kwargs):
        return workflow.request(token or self.analyst, path, body, **kwargs)

    def once(self, key, action):
        if key not in self.state:
            self.state[key] = action()
            self.save()
        return self.state[key]

    def named_resource(self, key, endpoint, body):
        """Recover a create whose response preceded a crash, using the unique run label."""
        def create_or_recover():
            rows = [r for r in self.get(endpoint) if r['name'] == body['name']]
            if len(rows) > 1:
                raise RuntimeError('Ambiguous demonstration resource: ' + key)
            if rows:
                if 'areaId' in body and rows[0].get('areaId') != body['areaId']:
                    raise RuntimeError('Demonstration resource belongs to another area')
                return rows[0]['id']
            pending = 'pending_' + key
            if self.state.get(pending):
                raise RuntimeError('Interrupted ' + key + ' creation is unresolved; inspect server records before retrying')
            self.state[pending] = True
            self.save()
            result = self.post('/areas' if key == 'area' else endpoint, body)['id']
            return result
        return self.once(key, create_or_recover)

    def check_review(self, review, disposition):
        if (review['reviewer'] != self.review_subject or review['reviewer'] == self.subject
                or review['disposition'] != disposition or not review['reason'].startswith('SCRIPTED DEMONSTRATION REVIEW:')):
            raise RuntimeError('Expected independent, explicitly labeled demonstration review')

    def reviewer(self):
        username = 'demo-reviewer-' + self.state['run']
        password = hmac.new(self.credentials['KEYCLOAK_ADMIN_PASSWORD'].encode(), username.encode(), hashlib.sha256).hexdigest()
        status, result, _ = auth.call(self.issuer.split('/realms/')[0] + '/realms/master/protocol/openid-connect/token', 'POST', body={
            'grant_type': 'password', 'client_id': 'admin-cli', 'username': self.credentials.get('KEYCLOAK_ADMIN_USERNAME', 'admin'),
            'password': self.credentials['KEYCLOAK_ADMIN_PASSWORD']}, form=True)
        if status != 200:
            raise RuntimeError('Demo reviewer administration authentication returned HTTP ' + str(status))
        admin = result['access_token']
        def request(path, method='GET', body=None):
            return workflow.batch.admin_request(admin, '/admin/realms/civiclens' + path, method, body)
        users = request('/users?' + urllib.parse.urlencode({'username': username, 'exact': 'true'}))
        if not users:
            request('/users', 'POST', {'username': username, 'enabled': True, 'firstName': 'Demo', 'lastName': 'Reviewer',
                'email': username + '@example.invalid', 'emailVerified': True,
                'credentials': [{'type': 'password', 'value': password, 'temporary': False}]})
            users = request('/users?' + urllib.parse.urlencode({'username': username, 'exact': 'true'}))
        uid = users[0]['id']
        if self.state.get('reviewer_id', uid) != uid:
            raise RuntimeError('Reviewer identity changed; refusing role modification')
        role = request('/roles/reviewer')
        path = '/users/' + uid + '/role-mappings/realm'
        if not any(r['id'] == role['id'] for r in request(path)):
            request(path, 'POST', [role])
        self.review_token, claims = auth.token(username, password)
        if claims['civiclens_subject'] == self.subject or 'reviewer' not in claims['roles']:
            raise RuntimeError('Independent authorized reviewer required')
        self.review_subject = claims['civiclens_subject']
        private_login = self.args.state.with_suffix('.reviewer.env')
        fd = os.open(private_login, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write('DEMO_REVIEWER_USERNAME=' + username + '\nDEMO_REVIEWER_PASSWORD=' + password + '\n')
        os.chmod(private_login, 0o600)
        self.state.update(reviewer_id=uid, reviewer_subject=self.review_subject)
        self.save()

    def source(self, item, folder):
        path = self.args.input_root / folder / item['file']
        if not path.exists() and self.args.download_inputs:
            filename = item.get('commons_file', item['file'])
            if folder == 'education':
                url = 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(filename) + '?width=960'
            else:
                digest = hashlib.md5(filename.encode()).hexdigest()
                url = 'https://upload.wikimedia.org/wikipedia/commons/' + digest[0] + '/' + digest[:2] + '/' + urllib.parse.quote(filename)
            req = urllib.request.Request(url, headers={'User-Agent': 'CivicLensDemo/1.0 (licensed demonstration inputs)'})
            with urllib.request.urlopen(req, timeout=60) as response:
                content = response.read(10 * 1024 * 1024 + 1)
            if len(content) > 10 * 1024 * 1024 or hashlib.sha256(content).hexdigest() != item['sha256']:
                raise ValueError('Downloaded image is not the approved exact source: ' + filename)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        if not path.exists():
            raise RuntimeError('Missing approved image ' + str(path) + '; use --download-inputs or copy the manifest-verified file here')
        return checked_bytes(path, item['sha256'])

    def denied(self, path):
        workflow.call(self.viewer, path, expected=404)

    def artifact(self, path):
        content = workflow.artifact(self.analyst, path)
        self.denied(path)
        self.artifacts[path] = {'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}

    def findings(self, domain):
        selected = [f for f in self.get('/areas/' + self.state['area'] + '/findings')['features'] if f['properties'].get('domain') == domain]
        if not selected:
            raise RuntimeError(domain + ' findings absent')
        for feature in selected:
            finding = self.get('/findings/' + feature['id'])
            self.denied('/findings/' + feature['id'])
            if not finding['provenance']:
                raise RuntimeError('Evidence provenance absent')
            for ref in finding['provenance']:
                evidence = self.get('/evidence/' + ref['evidenceId'])
                self.denied('/evidence/' + ref['evidenceId'])
                if evidence.get('artifactId'):
                    self.artifact('/artifacts/' + evidence['artifactId'] + '/content')

    def nutrition(self):
        items = json.loads((ROOT / 'experiments/nutrition/source-manifest.json').read_text())['validation_images']
        images = [self.source(item, 'nutrition') for item in items]
        institution = self.named_resource('institution', '/nutrition/institutions', {
            'areaId': self.state['area'], 'name': 'DEMONSTRATION ONLY — public food photographs ' + self.state['run']})
        self.post('/nutrition/institutions/' + institution + '/reviewers', {'subject': self.review_subject})
        self.state.setdefault('nutrition', [])
        for position, index in enumerate((0, 1, 0)):
            if len(self.state['nutrition']) <= position:
                item = items[index]
                meta = {'institutionId': institution, 'serviceDate': '2025-03-12', 'declaredMenu': ['Rice', 'Paratha', 'Dal'],
                    'foodOnlyConfirmed': True, 'authorizationBasis': 'Licensed public photograph; demonstration only, not a served-meal record',
                    'attribution': item['author'] + ' | ' + item['source'] + ' | ' + item['license_url']}
                receipt = self.post('/nutrition/observations', images[index], expected=202, headers={
                    'Content-Type': 'application/octet-stream', 'X-Nutrition-Metadata': encoded(meta),
                    'Idempotency-Key': 'demo-' + self.state['run'] + '-meal-' + str(position)})
                self.state['nutrition'].append(receipt)
                self.save()
            receipt = self.state['nutrition'][position]
            workflow.batch.wait_job(self.analyst, receipt['jobId'])
            row = self.get('/nutrition/observations/' + receipt['id'])
            if row['analysis']['recognition_status'] != 'HUMAN_REVIEW_REQUIRED':
                raise RuntimeError('Food recognition abstention was lost')
            if not row['reviews']:
                self.post('/nutrition/observations/' + row['id'] + '/reviews', {'disposition': 'DEFER', 'visibleItems': [],
                    'reason': 'SCRIPTED DEMONSTRATION REVIEW: no claim of meal provision, identity, nutrition or menu compliance.'}, token=self.review_token)
            row = self.get('/nutrition/observations/' + receipt['id'])
            self.check_review(row['reviews'][0], 'DEFER')
            if row['reviews'][0]['comparison']['status'] != 'DEFERRED':
                raise RuntimeError('Demonstration menu comparison must remain deferred')
            for ref in row['artifacts']:
                self.artifact('/nutrition/observations/' + row['id'] + '/artifacts/' + ref['id'])
            self.denied('/nutrition/observations/' + row['id'])
        last = self.get('/nutrition/observations/' + self.state['nutrition'][-1]['id'])
        if not any(alert['exact'] for alert in last['duplicateAlerts']):
            raise RuntimeError('Intentional repeated photograph not detected')
        self.findings('nutrition')
        print('Nutrition PASS ' + json.dumps(self.state['nutrition']), flush=True)

    def education(self):
        manifest = json.loads((ROOT / 'experiments/education/source-manifest.json').read_text())
        image = self.source({'file': 'empty-classroom.jpg', 'commons_file': 'Empty_class_room.jpg', 'sha256': manifest['retrievedSha256']}, 'education')
        facility = self.named_resource('facility', '/education/facilities', {'areaId': self.state['area'],
            'name': 'DEMONSTRATION ONLY — public classroom ' + self.state['run'],
            'declaredConditions': 'Illustrative registration only; image location is not verified; no compliance or defect claim.'})
        self.post('/education/facilities/' + facility + '/reviewers', {'subject': self.review_subject})
        # Recover the upload even if interrupted between the response and local checkpoint.
        photos = self.get('/education/facilities/' + facility + '/photos')
        if 'photo' not in self.state and photos:
            if len(photos) != 1 or photos[0]['sha256'] != manifest['retrievedSha256']:
                raise RuntimeError('Unexpected photos in demo facility')
            self.state['photo'] = photos[0]['id']
            self.save()
        metadata = {'category': 'CLASSROOM', 'viewpoint': 'demonstration', 'capturedAt': '2019-01-18T08:38:55Z',
            'sourceUrl': manifest['source'], 'license': manifest['license'], 'facilityOnlyAuthorized': True,
            'authorizationBasis': 'CC0 public empty classroom; prior visual inspection found no people',
            'attribution': manifest['creator'] + ' | ' + manifest['source'] + ' | Capture timezone unknown; UTC encoding assumption; location unverified'}
        photo = self.once('photo', lambda: self.post('/education/facilities/' + facility + '/photos', image,
            headers={'Content-Type': 'application/octet-stream', 'X-Education-Metadata': encoded(metadata)})['id'])
        state = next(p['privacyState'] for p in self.get('/education/facilities/' + facility + '/photos') if p['id'] == photo)
        if state == 'PENDING':
            # This exact checksum identifies the previously visually inspected, people-free image.
            self.post('/education/photos/' + photo + '/privacy-review', {'state': 'APPROVED', 'noPeopleConfirmed': True}, token=self.review_token)
        elif state != 'APPROVED':
            raise RuntimeError('Classroom privacy review not approved')
        self.artifact('/education/photos/' + photo + '/content')
        receipt = self.once('education', lambda: self.post('/education/photos/' + photo + '/inspections',
            headers={'Idempotency-Key': 'demo-' + self.state['run'] + '-classroom'}))
        workflow.batch.wait_job(self.analyst, receipt['jobId'])
        inspection = next(i for i in self.get('/education/facilities/' + facility + '/inspections') if i['jobId'] == receipt['jobId'])
        if not inspection['reviews']:
            self.post('/education/inspections/' + receipt['jobId'] + '/reviews', {'disposition': 'UNCERTAIN', 'candidates': [],
                'declaredComparison': 'UNASSESSED', 'expectedVersion': 0,
                'reason': 'SCRIPTED DEMONSTRATION REVIEW: no structural defect or real facility compliance claim.'}, token=self.review_token)
        inspection = next(i for i in self.get('/education/facilities/' + facility + '/inspections') if i['jobId'] == receipt['jobId'])
        self.check_review(inspection['reviews'][0], 'UNCERTAIN')
        if inspection['reviews'][0]['candidates'] or inspection['reviews'][0]['declaredComparison'] != 'UNASSESSED':
            raise RuntimeError('Demo inspection must not invent defects')
        self.denied('/jobs/' + receipt['jobId'])
        self.findings('education')
        print('Education PASS ' + json.dumps(receipt), flush=True)

    def intelligence(self):
        answer = self.once('answer', lambda: self.post('/intelligence/queries', {'question': 'Summarize nutrition and education', 'areaId': self.state['area']}))
        # Re-fetch on repeat runs; cached answers alone are not server evidence.
        answer = self.get('/intelligence/queries/' + answer['id'])
        if answer['abstained'] or {c['domain'] for c in answer['citations']} != {'nutrition', 'education'} or answer['mode'] != 'DETERMINISTIC':
            raise RuntimeError('Deterministic grounded answer or citations missing')
        for citation in answer['citations']:
            self.get('/findings/' + citation['findingId'])
        status, report, _ = api.api(self.analyst, '/intelligence/queries/' + answer['id'] + '/report')
        if status != 200 or not report:
            raise RuntimeError('Authorized report unavailable')
        self.denied('/intelligence/queries/' + answer['id'] + '/report')
        refusal = self.once('abstention', lambda: self.post('/intelligence/queries', {'question': 'Predict flood risk', 'areaId': self.state['area']}))
        if not self.get('/intelligence/queries/' + refusal['id'])['abstained']:
            raise RuntimeError('Unsupported question did not abstain')
        print('Intelligence PASS ' + json.dumps({'queryId': answer['id'], 'citations': len(answer['citations']), 'mode': answer['mode']}), flush=True)

    def counts(self):
        rows = self.get('/nutrition/observations?institutionId=' + self.state['institution'])
        inspections = self.get('/education/facilities/' + self.state['facility'] + '/inspections') if 'facility' in self.state else []
        return {'institutions': sum(x['id'] == self.state['institution'] for x in self.get('/nutrition/institutions')),
            'facilities': sum(x['id'] == self.state.get('facility') for x in self.get('/education/facilities')),
            'nutrition_observations': len(rows), 'nutrition_reviews': sum(len(r['reviews']) for r in rows),
            'education_photos': len(self.get('/education/facilities/' + self.state['facility'] + '/photos')) if 'facility' in self.state else 0,
            'education_inspections': len(inspections), 'education_reviews': sum(len(r['reviews']) for r in inspections)}

    def run(self):
        self.reviewer()
        self.named_resource('area', '/education/areas', {'name': 'DEMONSTRATION registration — photos not geolocated ' + self.state['run'],
            'geometry': api.polygon(72.90, 19.115, 72.925, 19.14)})
        self.nutrition()
        if self.args.only != 'nutrition':
            self.education()
            self.intelligence()
        counts = self.counts()
        if self.state.get('completed_counts') and self.state['completed_counts'] != counts:
            raise RuntimeError('Repeat execution changed demonstration record counts')
        if self.args.only != 'nutrition':
            self.state['completed_counts'] = counts
        self.state['verified_artifacts'] = self.artifacts
        self.save()
        print('Verified record counts ' + json.dumps(counts), flush=True)
        print('Artifact integrity and cross-user denial PASS: ' + str(len(self.artifacts)) + ' distinct retrieval paths', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-url', default='http://localhost:5173')
    p.add_argument('--issuer', help='Defaults to OIDC_ISSUER_URI in the environment file')
    p.add_argument('--env-file', type=Path, default=ROOT / '.env')
    p.add_argument('--state', type=Path, default=ROOT / 'outputs/demo/state.json')
    p.add_argument('--input-root', type=Path, default=ROOT / 'outputs/demo/inputs')
    p.add_argument('--download-inputs', action='store_true')
    p.add_argument('--only', choices=['nutrition', 'all'], default='all')
    args = p.parse_args()
    os.umask(0o077)
    args.state.parent.mkdir(parents=True, exist_ok=True)
    with args.state.with_suffix('.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        Loader(args).run()

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # HTTP errors may contain signed URLs; do not dump response bodies or secrets.
        print('Demo loader stopped: ' + (str(exc) if isinstance(exc, (RuntimeError, ValueError, FileNotFoundError)) else type(exc).__name__), file=sys.stderr)
        sys.exit(1)
