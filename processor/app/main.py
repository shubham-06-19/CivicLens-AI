"""Private asynchronous processing API with explicit domain processor registration."""
import asyncio, os, uuid, json, base64, logging
from datetime import datetime, timezone
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from app.core.models import ArtifactRef, ExecutionRequest, ExecutionResult, ExecutionState, ProcessingError
from app.core.artifacts import LocalArtifactStore
from app.core.registry import ProcessorRegistry
from app.core.errors import ProcessorError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

app=FastAPI(title="CivicLens Processor", version="1.0.0")
logger=logging.getLogger(__name__)
registry=ProcessorRegistry()
store=LocalArtifactStore(os.getenv("ARTIFACT_ROOT", "/var/lib/civiclens/artifacts"), int(os.getenv("MAX_ARTIFACT_BYTES", str(512*1024*1024))))
results={}; tasks={}; request_hashes={}; semaphore=asyncio.Semaphore(int(os.getenv("MAX_CONCURRENT_EXECUTIONS", "1")))
TIMEOUT=int(os.getenv("PROCESSOR_TIMEOUT_SECONDS", "900"))

MAX_BODY = 2 * 1024 * 1024
MAX_EXECUTIONS = 256
RETENTION_SECONDS = 3600


class ExecutionBodyLimit:
    """Bound JSON before FastAPI parsing, including requests without a length."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_BODY:
                return await JSONResponse({"detail": "Request too large"}, status_code=413)(scope, receive, send)
            body.extend(chunk)
            if not message.get("more_body"):
                break

        async def replay():
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(ExecutionBodyLimit)


def expire_execution(key, result):
    # A delayed callback must never purge a replacement execution.
    if results.get(key) is result:
        results.pop(key)
        request_hashes.pop(key, None)


def introspect_service_token(token: str) -> dict:
    url=os.getenv("PROCESSOR_TOKEN_INTROSPECTION_URL")
    client_id=os.getenv("PROCESSOR_CLIENT_ID")
    client_secret=os.getenv("PROCESSOR_CLIENT_SECRET")
    if not url or not client_id or not client_secret:
        raise RuntimeError("Processor OIDC introspection is not configured")
    body=urlencode({"token":token,"token_type_hint":"access_token"}).encode()
    basic=base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    request=Request(url,data=body,headers={"Authorization":"Basic "+basic,"Content-Type":"application/x-www-form-urlencoded"})
    with urlopen(request,timeout=3) as response:
        return json.loads(response.read())

async def authorize(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,detail="Unauthorized")
    token=authorization[7:]
    if not token or len(token)>16384:
        raise HTTPException(401,detail="Unauthorized")
    try:
        claims=await asyncio.to_thread(introspect_service_token,token)
    except Exception:
        raise HTTPException(503,detail="Processor identity service is unavailable") from None
    audience=claims.get("aud",[])
    if isinstance(audience,str): audience=[audience]
    valid=(claims.get("active") is True and claims.get("iss")==os.getenv("OIDC_ISSUER")
           and "civiclens-processor" in audience
           and claims.get("client_id")==os.getenv("PROCESSOR_CLIENT_ID"))
    if not valid: raise HTTPException(401,detail="Unauthorized")

async def diagnostic(req, context):
    context.check_cancelled()
    data={"diagnostic": True, "executionId": req.execution_id, "contractVersion": req.contract_version}
    ref=store.put("diagnostics/{}/result.json".format(req.execution_id), __import__('json').dumps(data,sort_keys=True).encode(), "application/json", "diag-"+req.execution_id)
    return {"diagnostic":True,"output_artifacts":[ref.model_dump()]}
registry.register("smoke","diagnostic",diagnostic)

# Domain registrations are explicit and share the same scoped artifact store.
from app.domains.water.processor import process_water
from app.domains.flood.processor import register as register_flood
from app.domains.heat.plugin import register as register_heat
from app.domains.atmosphere.processor import register_atmosphere_processors
from app.domains.nutrition.processor import register as register_nutrition
from app.domains.roads.processor import register as register_roads
from app.domains.sanitation.processor import register as register_sanitation
from app.domains.education.processor import register as register_education
from app.domains.development.processor import register_development

registry.register("water", "analysis", process_water)
register_flood(registry, store)
register_heat(registry)
register_atmosphere_processors(registry, store)
register_nutrition(registry, store)
register_roads(registry)
register_sanitation(registry, store)
register_education(registry, store)
register_development(registry)

class Context:
    def __init__(self, req): self.execution_id=req.execution_id; self.correlation_id=req.correlation_id
    def check_cancelled(self): return None

async def run(req, result):
    result.state=ExecutionState.RUNNING
    try:
        fn=registry.resolve(req.domain,req.operation)
        left=(req.deadline_at-datetime.now(timezone.utc)).total_seconds()
        if left<=0: raise ProcessorError("DEADLINE_EXCEEDED","Execution deadline passed",True)
        async with asyncio.timeout(min(TIMEOUT, left)):
            async with semaphore:
                out = await fn(req, Context(req))
        result.output_artifacts=[ArtifactRef.model_validate(ref) for ref in out.pop("output_artifacts",[])]; result.result=out; result.state=ExecutionState.SUCCEEDED
    except asyncio.TimeoutError:
        result.state=ExecutionState.FAILED; result.error=ProcessingError(code="EXECUTION_TIMEOUT",safe_message="Execution timed out",retryable=True,correlation_id=req.correlation_id)
    except ProcessorError as e:
        result.state=ExecutionState.FAILED; result.error=ProcessingError(code=e.code,safe_message=e.safe_message,retryable=e.retryable,correlation_id=req.correlation_id)
    except Exception:
        logger.exception("Processor execution failed for %s", req.execution_id)
        result.state=ExecutionState.FAILED; result.error=ProcessingError(code="PROCESSING_FAILED",safe_message="Processor failed",correlation_id=req.correlation_id)

    finally:
        tasks.pop(req.execution_id, None)
        asyncio.get_running_loop().call_later(RETENTION_SECONDS, expire_execution, req.execution_id, result)


@app.get("/health/live")
async def live(): return {"status":"live"}

@app.get("/health/ready")
async def ready(): return {"status":"ready","registeredProcessors":len(registry._items)}

@app.post("/internal/v1/executions",status_code=202)
async def submit(req: ExecutionRequest, authorization: str | None=Header(default=None)):
    await authorize(authorization)
    digest=__import__('hashlib').sha256(req.model_dump_json().encode()).hexdigest()
    if req.execution_id in request_hashes:
        if request_hashes[req.execution_id]!=digest: raise HTTPException(409,detail="Execution identifier conflict")
        return {"execution_id":req.execution_id,"state":results[req.execution_id].state,"correlation_id":req.correlation_id}
    if len(results) >= MAX_EXECUTIONS:
        raise HTTPException(503, detail="Execution capacity reached", headers={"Retry-After": "60"})
    request_hashes[req.execution_id]=digest
    result=ExecutionResult(execution_id=req.execution_id,job_id=req.job_id,state=ExecutionState.ACCEPTED,correlation_id=req.correlation_id); results[req.execution_id]=result
    tasks[req.execution_id]=asyncio.create_task(run(req,result))
    return {"execution_id":req.execution_id,"state":result.state,"correlation_id":req.correlation_id}

@app.get("/internal/v1/executions/{execution_id}")
async def get_execution(execution_id: str, authorization: str | None=Header(default=None)):
    # Internal result retrieval is service-authenticated just like submission.
    await authorize(authorization)
    if execution_id not in results: raise HTTPException(404,detail="Execution not found")
    return results[execution_id]

@app.exception_handler(ProcessorError)
async def processor_error(_, exc): return JSONResponse(status_code=422,content={"type":"about:blank","title":"Processing request failed","status":422,"code":exc.code,"correlationId":"unknown","retryable":exc.retryable})
