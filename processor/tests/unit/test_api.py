from fastapi.testclient import TestClient
from app.main import app
from datetime import datetime, timedelta, timezone

def test_health_endpoints():
    c=TestClient(app)
    assert c.get('/health/live').status_code==200
    r=c.get('/health/ready')
    assert r.status_code==200 and r.json()['registeredProcessors']>=1

def test_internal_api_fails_closed_without_service_token(monkeypatch):
    monkeypatch.delenv('PROCESSOR_SERVICE_TOKEN',raising=False)
    c=TestClient(app)
    r=c.post('/internal/v1/executions',json={})
    assert r.status_code==422

def test_private_diagnostic_submission_contract(monkeypatch):
    monkeypatch.setenv('PROCESSOR_SERVICE_TOKEN','test-only')
    c=TestClient(app)
    request={"execution_id":"test_exec_1","job_id":"job_1","domain":"smoke","operation":"diagnostic","contract_version":"1.0","deadline_at":(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(),"correlation_id":"corr_1"}
    assert c.post('/internal/v1/executions',json=request).status_code==401
    r=c.post('/internal/v1/executions',json=request,headers={"Authorization":"Bearer test-only"})
    assert r.status_code==202 and r.json()['executionId']=='test_exec_1'
