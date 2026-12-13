from fastapi.testclient import TestClient
from app.main import app
from datetime import datetime, timedelta, timezone

def test_health_endpoints():
    c=TestClient(app)
    assert c.get('/health/live').status_code==200
    r=c.get('/health/ready')
    assert r.status_code==200 and r.json()['registeredProcessors']>=1

def test_internal_api_fails_closed_without_oidc_client(monkeypatch):
    monkeypatch.delenv('PROCESSOR_CLIENT_ID',raising=False)
    c=TestClient(app)
    request={"execution_id":"test_exec_2","job_id":"job_2","domain":"smoke","operation":"diagnostic","contract_version":"1.0","deadline_at":(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(),"correlation_id":"corr_2"}
    r=c.post('/internal/v1/executions',json=request,headers={"Authorization":"Bearer test-only"})
    assert r.status_code==503

def test_private_diagnostic_submission_contract(monkeypatch):
    monkeypatch.setenv('PROCESSOR_CLIENT_ID','civiclens-backend')
    monkeypatch.setenv('PROCESSOR_CLIENT_SECRET','test-secret')
    monkeypatch.setenv('PROCESSOR_TOKEN_INTROSPECTION_URL','http://identity/introspect')
    monkeypatch.setenv('OIDC_ISSUER','http://identity/realms/civiclens')
    monkeypatch.setattr('app.main.introspect_service_token',lambda token:{"active":token=="good","iss":"http://identity/realms/civiclens","aud":["civiclens-processor"],"client_id":"civiclens-backend"})
    c=TestClient(app)
    request={"execution_id":"test_exec_1","job_id":"job_1","domain":"smoke","operation":"diagnostic","contract_version":"1.0","deadline_at":(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(),"correlation_id":"corr_1"}
    assert c.post('/internal/v1/executions',json=request,headers={"Authorization":"Bearer bad"}).status_code==401
    r=c.post('/internal/v1/executions',json=request,headers={"Authorization":"Bearer good"})
    assert r.status_code==202 and r.json()['execution_id']=='test_exec_1'
