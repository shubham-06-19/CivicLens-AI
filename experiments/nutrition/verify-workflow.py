"""Exercise the isolated Nutrition stack with attributed local food photos. Never print secrets."""
import base64
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

root=Path(__file__).resolve().parent
env=dict(line.split('=',1) for line in (root/'.env.local').read_text().splitlines() if '=' in line)
issuer='http://localhost:19180/realms/civiclens'
api='http://localhost:15973/api/v1'

def request(url,method='GET',token=None,data=None,headers=None,expected=(200,)):
    h=dict(headers or {})
    if token: h['Authorization']='Bearer '+token
    if isinstance(data,(dict,list)):
        data=json.dumps(data).encode();h['Content-Type']='application/json'
    req=urllib.request.Request(url,data=data,headers=h,method=method)
    try:
        with urllib.request.urlopen(req,timeout=45) as res: status,body,head=res.status,res.read(),res.headers
    except urllib.error.HTTPError as exc: status,body,head=exc.code,exc.read(),exc.headers
    if status not in expected: raise RuntimeError(f'{method} request returned HTTP {status}')
    return body,head

def token(user,password):
    data=urllib.parse.urlencode({'grant_type':'password','client_id':'civiclens-e2e','scope':'openid',
                                'username':user,'password':password}).encode()
    body,_=request(issuer+'/protocol/openid-connect/token','POST',data=data,
                   headers={'Content-Type':'application/x-www-form-urlencoded'})
    return json.loads(body)['access_token']

def api_json(path,access,method='GET',data=None,headers=None,expected=(200,)):
    body,_=request(api+path,method,access,data,headers,expected)
    return json.loads(body) if body else None

def provision_reviewer():
    # This changes only the isolated development realm. Production role provisioning is external.
    form=urllib.parse.urlencode({'grant_type':'password','client_id':'admin-cli','username':'admin',
                                'password':env['KEYCLOAK_ADMIN_PASSWORD']}).encode()
    body,_=request('http://localhost:19180/realms/master/protocol/openid-connect/token','POST',data=form,
                   headers={'Content-Type':'application/x-www-form-urlencoded'})
    admin=json.loads(body)['access_token']; base='http://localhost:19180/admin/realms/civiclens'
    subject=env.get('DEV_VIEWER_USERNAME','nutrition-viewer')
    body,_=request(base+'/users?'+urllib.parse.urlencode({'username':subject,'exact':'true'}),token=admin)
    user=json.loads(body)[0]['id']
    body,_=request(base+'/roles/reviewer',token=admin); role=json.loads(body)
    request(base+'/users/'+user+'/role-mappings/realm','POST',admin,[role],expected=(204,))
    return subject

def main():
    analyst=token(env.get('DEV_ANALYST_USERNAME','nutrition-analyst'),env['DEV_ANALYST_PASSWORD'])
    viewer=token(env.get('DEV_VIEWER_USERNAME','nutrition-viewer'),env['DEV_VIEWER_PASSWORD'])
    request(api+'/nutrition/institutions',expected=(401,))
    area=api_json('/areas',analyst,'POST',{'name':'Nutrition validation AOI','geometry':{'type':'Polygon','coordinates':[[[72.90,19.12],[72.901,19.12],[72.901,19.121],[72.90,19.121],[72.90,19.12]]]}} ,expected=(200,201))
    institution=api_json('/nutrition/institutions',analyst,'POST',{'areaId':area['id'],'name':'Nutrition validation institution'})
    request(api+'/nutrition/observations?institutionId='+institution['id'],token=viewer,expected=(404,))
    manifest=json.loads((root/'source-manifest.json').read_text())
    jobs=[]
    for index in (0,1,0):
        item=manifest['validation_images'][index]
        meta={'institutionId':institution['id'],'serviceDate':'2025-03-12','declaredMenu':['Rice','Dal'],
              'foodOnlyConfirmed':True,'authorizationBasis':'CC BY-SA 4.0 public food photograph',
              'attribution':item['author']+' | '+item['source']+' | '+item['license_url']}
        encoded=base64.urlsafe_b64encode(json.dumps(meta).encode()).decode().rstrip('=')
        data=(root/'output'/item['file']).read_bytes()
        headers={'Content-Type':'application/octet-stream','X-Nutrition-Metadata':encoded,
                 'Idempotency-Key':'validation-'+str(time.time_ns())}
        receipt=api_json('/nutrition/observations',analyst,'POST',data,headers,expected=(202,))
        if not jobs:
            replay=api_json('/nutrition/observations',analyst,'POST',data,headers,expected=(202,))
            if replay['id']!=receipt['id']: raise RuntimeError('Idempotent replay created a new observation')
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            job=api_json('/jobs/'+receipt['jobId'],analyst)
            if job['state'] in ('SUCCEEDED','FAILED','CANCELLED'): break
            time.sleep(2)
        if job['state']!='SUCCEEDED': raise RuntimeError('Nutrition job ended in '+job['state'])
        jobs.append(receipt)
    history=api_json('/nutrition/observations?institutionId='+institution['id'],analyst)
    by_id={o['id']:o for o in history}
    last=by_id[jobs[-1]['id']]
    if not any(a['exact'] for a in last['duplicateAlerts']): raise RuntimeError('Exact duplicate was not reported')
    if last['analysis']['embedding_model']['status']!='VERIFIED': raise RuntimeError('CPU embedding was not available')
    detail=api_json('/nutrition/observations/'+last['id'],analyst)
    if detail['id']!=last['id']: raise RuntimeError('Observation detail mismatch')
    request(api+'/nutrition/observations/'+last['id'],token=viewer,expected=(404,))
    api_json('/nutrition/observations/'+last['id']+'/similar',analyst)
    image,headers=request(api+'/nutrition/observations/'+last['id']+'/artifacts/'+last['imageId'],token=analyst)
    if hashlib.sha256(image).hexdigest()!=headers['X-Content-SHA256']: raise RuntimeError('Image checksum mismatch')
    request(api+'/nutrition/observations/'+last['id']+'/artifacts/'+last['imageId'],token=viewer,expected=(404,))
    forged=api_json('/nutrition/analyses',analyst,'POST',{'areaId':area['id'],'parameterVersion':'nutrition-v1',
        'parameters':{'foodOnlyConfirmed':True,'authorizationBasis':'test','observationId':'forged',
        'imageArtifact':{'artifact_id':'test','key':'nutrition-input/test.jpg','sha256':'0'*64,
                         'media_type':'image/jpeg','byte_size':1}}},
        {'Content-Type':'application/json','Idempotency-Key':'forged-'+str(time.time_ns())},expected=(202,))
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        forged_job=api_json('/jobs/'+forged['jobId'],analyst)
        if forged_job['state'] in ('SUCCEEDED','FAILED','CANCELLED'): break
        time.sleep(2)
    if forged_job['state']!='FAILED': raise RuntimeError('Unsigned generic job was not rejected')
    subject=provision_reviewer()
    api_json('/nutrition/institutions/'+institution['id']+'/reviewers',analyst,'POST',{'subject':subject})
    reviewer=token(subject,env['DEV_VIEWER_PASSWORD'])
    review=api_json('/nutrition/observations/'+last['id']+'/reviews',reviewer,'POST',
                    {'disposition':'CORRECT','visibleItems':['Rice'],'reason':'Local validation of assisted review'})
    if review['comparison']['notObserved']!=['Dal']: raise RuntimeError('Review comparison mismatch')
    request(api+'/nutrition/observations/'+last['id']+'/artifacts/'+last['imageId'],token=reviewer)
    print(json.dumps({'review_persisted':True,'reviewer_access_verified':True,'idempotent_replay':True,'unsigned_job_rejected':True,'jobs_succeeded':len(jobs),'observations':len(history),'exact_duplicate':True,
                      'image_checksum_verified':True,'unauthorized_access_denied':True,
                      'embedding_status':last['analysis']['embedding_model']['status'],
                      'recognition_status':last['analysis']['recognition_status']},indent=2))

if __name__=='__main__': main()
