import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import main
from app.core.models import ExecutionRequest, ExecutionState


def request(key):
    return ExecutionRequest(execution_id=key, job_id=key, domain="smoke", operation="diagnostic",
                            contract_version="1", correlation_id=key,
                            deadline_at=datetime.now(timezone.utc) + timedelta(seconds=60))


def test_body_limit_and_invalid_json(monkeypatch):
    monkeypatch.setattr(main, "MAX_BODY", 32)
    with TestClient(main.app) as client:
        path = "/internal/v1/executions"
        assert client.post(path, content=iter([b"x"*20, b"x"*13])).status_code == 413
        assert client.post(path, json={}).status_code == 422


def test_expiry_preserves_artifacts_and_rejects_conflicts(monkeypatch, tmp_path):
    async def auth(_):
        pass

    async def exercise():
        monkeypatch.setattr(main, "authorize", auth)
        monkeypatch.setattr(main, "RETENTION_SECONDS", 0.03)
        monkeypatch.setattr(main, "store", main.LocalArtifactStore(tmp_path))
        req = request("expiry")
        await main.submit(req)
        await main.tasks[req.execution_id]
        result = main.results[req.execution_id]
        assert result.state == ExecutionState.SUCCEEDED
        assert (await main.submit(req))["state"] == result.state
        with pytest.raises(HTTPException) as conflict:
            await main.submit(req.model_copy(update={"job_id":"different"}))
        assert conflict.value.status_code == 409
        await asyncio.sleep(0.06)
        assert req.execution_id not in main.request_hashes
        assert req.execution_id not in main.tasks
        with pytest.raises(HTTPException) as missing:
            await main.get_execution(req.execution_id)
        assert missing.value.status_code == 404
        assert main.store.read(result.output_artifacts[0])

    asyncio.run(exercise())


def test_queue_timeout_capacity_and_concurrency(monkeypatch):
    async def auth(_):
        pass

    async def exercise():
        calls = []
        async def blocked(req, context):
            calls.append(req.execution_id)
            await asyncio.Event().wait()

        monkeypatch.setattr(main, "authorize", auth)
        monkeypatch.setattr(main, "results", {})
        monkeypatch.setattr(main, "request_hashes", {})
        monkeypatch.setattr(main, "semaphore", asyncio.Semaphore(1))
        monkeypatch.setattr(main, "MAX_EXECUTIONS", 2)
        monkeypatch.setattr(main, "TIMEOUT", 0.05)
        monkeypatch.setattr(main.registry, "resolve", lambda *_: blocked)
        for key in ("first","second"):
            await main.submit(request(key))
        with pytest.raises(HTTPException) as full:
            await main.submit(request("third"))
        assert full.value.status_code == 503
        await asyncio.gather(main.tasks["first"], main.tasks["second"])
        assert calls == ["first"]
        assert all(r.error.code == "EXECUTION_TIMEOUT" for r in main.results.values())

    asyncio.run(exercise())
