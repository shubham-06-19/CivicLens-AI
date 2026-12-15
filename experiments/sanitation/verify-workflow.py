"""Verify the isolated stack using previously acquired, attributed real images."""
import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

root=Path(__file__).resolve().parent
env=dict(line.split('=',1) for line in (root/'.env.local').read_text().splitlines() if '=' in line)
issuer='http://localhost:19380/realms/civiclens'
api='http://localhost:16073/api/v1'


def request(url,method='GET',token=None,data=None,headers=None,expected=(200,)):
    h=dict(headers or {})
    if token: h['Authorization']='Bearer '+token
    if isinstance(data,(dict,list)):
        data=json.dumps(data).encode();h['Content-Type']='application/json'
    req=urllib.request.Request(url,data=data,headers=h,method=method)
    try:
        with urllib.request.urlopen(req,timeout=60) as res: status,body,head=res.status,res.read(),res.headers
    except urllib.error.HTTPError as exc: status,body,head=exc.code,exc.read(),exc.headers
    if status not in expected: raise RuntimeError(f'{method} returned HTTP {status}')
    return body,head


def token(user,password):
    form=urllib.parse.urlencode({'grant_type':'password','client_id':'civiclens-e2e','scope':'openid','username':user,'password':password}).encode()
    body,_=request(issuer+'/protocol/openid-connect/token','POST',data=form,headers={'Content-Type':'application/x-www-form-urlencoded'})
    return json.loads(body)['access_token']


def call(path,access,method='GET',data=None,headers=None,expected=(200,)):
    body,_=request(api+path,method,access,data,headers,expected)
    return json.loads(body) if body else None


def reviewer_role():
    form=urllib.parse.urlencode({'grant_type':'password','client_id':'admin-cli','username':'admin','password':env['KEYCLOAK_ADMIN_PASSWORD']}).encode()
    body,_=request('http://localhost:19380/realms/master/protocol/openid-connect/token','POST',data=form,headers={'Content-Type':'application/x-www-form-urlencoded'})
    admin=json.loads(body)['access_token'];base='http://localhost:19380/admin/realms/civiclens'
    subject=env.get('DEV_VIEWER_USERNAME','sanitation-viewer')
    body,_=request(base+'/users?'+urllib.parse.urlencode({'username':subject,'exact':'true'}),token=admin)
    uid=json.loads(body)[0]['id']
    body,_=request(base+'/roles/reviewer',token=admin)
    request(base+'/users/'+uid+'/role-mappings/realm','POST',admin,[json.loads(body)],expected=(204,))
    return subject


def main():
    source=Path(os.environ['SANITATION_VALIDATION_SOURCE'])
    manifest=json.loads((root/'source-manifest.json').read_text())['images']
    analyst=token(env.get('DEV_ANALYST_USERNAME','sanitation-analyst'),env['DEV_ANALYST_PASSWORD'])
    viewer=token(env.get('DEV_VIEWER_USERNAME','sanitation-viewer'),env['DEV_VIEWER_PASSWORD'])
    request(api+'/sanitation/areas',expected=(401,))
    area=call('/areas',analyst,'POST',{'name':'Sanitation workflow validation','geometry':{'type':'Polygon',
      'coordinates':[[[72.90,19.115],[72.92,19.115],[72.92,19.14],[72.90,19.14],[72.90,19.115]]]}},expected=(200,201))
    call('/sanitation/runs?areaId='+area['id'],viewer,expected=(404,))
    jobs=[]
    for index in (0,1,0):
        item=manifest[index];data=(source/'images'/(str(item['image_id'])+'.jpg')).read_bytes()
        if hashlib.sha256(data).hexdigest()!=item['sha256']: raise RuntimeError('Source checksum mismatch')
        meta={'areaId':area['id'],'capturedAt':item['captured_at'],'longitude':item['longitude'],'latitude':item['latitude'],
              'authorizedNoPeople':True,'authorizationBasis':'CC BY-SA 4.0 licensed Mapillary example',
              'attribution':item['attribution']}
        encoded=base64.urlsafe_b64encode(json.dumps(meta).encode()).decode().rstrip('=')
        headers={'Content-Type':'application/octet-stream','X-Sanitation-Metadata':encoded,'Idempotency-Key':'validation-'+str(time.time_ns())}
        receipt=call('/sanitation/observations',analyst,'POST',data,headers,expected=(202,))
        if not jobs:
            replay=call('/sanitation/observations',analyst,'POST',data,headers,expected=(202,))
            if replay['runId']!=receipt['runId']: raise RuntimeError('Replay mismatch')
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            job=call('/jobs/'+receipt['jobId'],analyst)
            if job['state'] in ('SUCCEEDED','FAILED','CANCELLED'): break
            time.sleep(2)
        if job['state']!='SUCCEEDED': raise RuntimeError('Job ended in '+job['state'])
        jobs.append(receipt)
    runs=[call('/sanitation/runs/'+j['runId'],analyst)['observations'][0] for j in jobs]
    last=runs[-1]
    if not any(x['exact'] for x in last['duplicateAlerts']): raise RuntimeError('Exact duplicate missing')
    if last['details']['model']['status']!='VERIFIED': raise RuntimeError('Offline embedding missing')
    path='/sanitation/observations/'+last['id']+'/artifacts/'+last['imageId']
    image,headers=request(api+path,token=analyst)
    if hashlib.sha256(image).hexdigest()!=headers['X-Content-SHA256']: raise RuntimeError('Artifact checksum mismatch')
    request(api+path,token=viewer,expected=(404,))
    report,report_headers=request(api+'/sanitation/observations/'+last['id']+'/artifacts/'+last['reportId'],token=analyst)
    if hashlib.sha256(report).hexdigest()!=report_headers['X-Content-SHA256'] or json.loads(report)['status']!='EXPLORATORY_ONLY':
        raise RuntimeError('Report integrity or status mismatch')
    call('/sanitation/observations/'+last['id'],viewer,expected=(404,))
    subject=reviewer_role()
    call('/sanitation/areas/'+area['id']+'/reviewers',analyst,'POST',{'subject':subject})
    reviewer=token(subject,env['DEV_VIEWER_PASSWORD'])
    review=call('/sanitation/observations/'+last['id']+'/reviews',reviewer,'POST',
      {'status':'UNCERTAIN','candidates':[],'expectedVersion':0,'reason':'Workflow validation; no waste claim'})
    saved=call('/sanitation/observations/'+last['id'],reviewer)
    if saved['reviews'][0]['version']!=review['version']: raise RuntimeError('Review did not persist')
    comparison=call('/sanitation/comparison?'+urllib.parse.urlencode({'first':runs[0]['id'],'second':runs[1]['id']}),analyst)
    if comparison['status']!='INSUFFICIENT_SPATIAL_OR_TEMPORAL_OVERLAP': raise RuntimeError('Spatially separated views must not be treated as comparable')
    findings=call('/sanitation/areas/'+area['id']+'/findings',reviewer)
    if findings: raise RuntimeError('Uncertain review must not create a candidate finding')
    request('http://localhost:16073/sanitation')
    print(json.dumps({'jobs_succeeded':len(jobs),'observations':len(runs),'idempotent_replay':True,'exact_duplicate':True,
      'artifact_checksum_verified':True,'unauthorized_access_denied':True,'review_persisted':True,
      'reviewer_grant_verified':True,'comparison_status':comparison['status'],'frontend_route':200,
      'embedding_status':last['details']['model']['status'],'embedding_seconds':[r['details']['embedding_seconds'] for r in runs],
      'detection_status':last['details']['detection_status']},indent=2))


if __name__=='__main__': main()
