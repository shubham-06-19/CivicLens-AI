from fastapi.testclient import TestClient
from app.main import app

def test_health_endpoints():
    c=TestClient(app)
    assert c.get('/health/live').status_code==200
    r=c.get('/health/ready')
    assert r.status_code==200 and r.json()['registeredProcessors']>=1
