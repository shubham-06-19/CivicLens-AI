#!/usr/bin/env python3
"""Run the local OIDC -> AOI -> diagnostic job -> persisted result workflow."""
import base64
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ISSUER = "http://localhost:8180/realms/civiclens"
FRONTEND = "http://localhost:5173"


def local_env():
    values = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def call(url, method="GET", token=None, body=None, headers=None, form=False, raw=False):
    data = None if body is None else (urllib.parse.urlencode(body).encode() if form else json.dumps(body).encode())
    request_headers = dict(headers or {})
    if data is not None:
        request_headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
    if token:
        request_headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            payload = response.read()
            parsed = json.loads(payload) if not raw and "json" in response.headers.get("Content-Type", "") else payload
            return response.status, parsed, response.headers
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = raw
        return exc.code, parsed, exc.headers


def token(username, password):
    status, response, _ = call(ISSUER + "/protocol/openid-connect/token", "POST", body={
        "grant_type": "password", "client_id": "civiclens-e2e", "username": username,
        "password": password, "scope": "openid",
    }, form=True)
    if status != 200 or not response.get("access_token"):
        raise RuntimeError(f"OIDC token request failed ({status})")
    raw = response["access_token"].split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
    if claims.get("iss") != ISSUER or "civiclens-api" not in claims.get("aud", []):
        raise RuntimeError("OIDC token issuer or audience did not match the API contract")
    if not claims.get("civiclens_subject"):
        raise RuntimeError("OIDC token stable local subject claim is missing")
    return response["access_token"], claims


def expect(status, expected, operation):
    actual, payload = status if isinstance(status, tuple) else (status, None)
    if actual != expected:
        code = payload.get("code", "unknown") if isinstance(payload, dict) else "unknown"
        detail = payload.get("detail", "") if isinstance(payload, dict) else ""
        raise RuntimeError(f"{operation} returned HTTP {actual} ({code}), expected {expected}: {detail}")


def run():
    env = local_env()
    analyst, analyst_claims = token(env["DEV_ANALYST_USERNAME"], env["DEV_ANALYST_PASSWORD"])
    if "analyst" not in analyst_claims.get("roles", []):
        raise RuntimeError("Analyst role claim is missing")
    viewer, viewer_claims = token(env["DEV_VIEWER_USERNAME"], env["DEV_VIEWER_PASSWORD"])
    if "viewer" not in viewer_claims.get("roles", []):
        raise RuntimeError("Viewer role claim is missing")

    status, _, _ = call(FRONTEND + "/")
    expect(status, 200, "Frontend shell")
    status, _, _ = call(FRONTEND + "/api/v1/jobs/not-a-job")
    expect(status, 401, "Unauthenticated API request")

    invalid_status, rejected, _ = call(FRONTEND + "/api/v1/areas", "POST", analyst, {
        "name": "invalid-e2e", "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [0, 1], [1, 0], [0, 0]]]}
    })
    if invalid_status < 400:
        raise RuntimeError("Self-intersecting AOI was accepted")

    area_geojson = {"type": "Polygon", "coordinates": [[[72.895, 19.115], [72.905, 19.115], [72.905, 19.125], [72.895, 19.125], [72.895, 19.115]]]}
    status, area, _ = call(FRONTEND + "/api/v1/areas", "POST", analyst, {"name": "CL-D01-006D diagnostic AOI", "geometry": area_geojson})
    expect((status, area), 200, "AOI creation")
    request_body = {"areaId": area["id"], "parameterVersion": "diagnostic-v1", "parameters": {"purpose": "foundation-smoke"}}
    idem = "cl006d-diagnostic-" + str(int(time.time()))
    headers = {"Idempotency-Key": idem}
    status, accepted, _ = call(FRONTEND + "/api/v1/diagnostics/analyses", "POST", analyst, request_body, headers)
    expect(status, 202, "Diagnostic submission")
    duplicate_status, duplicate, _ = call(FRONTEND + "/api/v1/diagnostics/analyses", "POST", analyst, request_body, headers)
    expect(duplicate_status, 202, "Idempotent duplicate submission")
    if accepted["jobId"] != duplicate["jobId"]:
        raise RuntimeError("Duplicate submission created a second job")

    job = None
    for _ in range(90):
        status, job, _ = call(FRONTEND + "/api/v1/jobs/" + accepted["jobId"], token=analyst)
        expect(status, 200, "Job polling")
        if job["state"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    if not job or job["state"] != "SUCCEEDED":
        raise RuntimeError(f"Diagnostic job did not succeed (state={job and job.get('state')})")

    status, collection, _ = call(FRONTEND + f"/api/v1/areas/{area['id']}/findings?limit=100", token=analyst)
    expect(status, 200, "Frontend same-origin findings API")
    if collection.get("type") != "FeatureCollection" or not collection.get("features"):
        raise RuntimeError("Diagnostic finding was not returned as a GeoJSON FeatureCollection")
    finding_id = collection["features"][0]["id"]
    status, finding, _ = call(FRONTEND + "/api/v1/findings/" + finding_id, token=analyst)
    expect(status, 200, "Finding retrieval")
    if not finding.get("provenance"):
        raise RuntimeError("Finding provenance was not persisted")
    evidence_id = finding["provenance"][0]["evidenceId"]
    status, evidence, _ = call(FRONTEND + "/api/v1/evidence/" + evidence_id, token=analyst)
    expect(status, 200, "Evidence retrieval")
    if not evidence.get("artifactId"):
        raise RuntimeError("Evidence does not reference its persisted artifact")
    artifact_url = FRONTEND + f"/api/v1/artifacts/{evidence['artifactId']}/content"
    status, artifact, artifact_headers = call(artifact_url, token=analyst, raw=True)
    expect(status, 200, "Authorized artifact retrieval")
    digest = hashlib.sha256(artifact).hexdigest()
    if digest != artifact_headers.get("X-Content-SHA256") or len(artifact) != int(artifact_headers.get("Content-Length", -1)):
        raise RuntimeError("Artifact content size or SHA-256 does not match persisted metadata")
    denied_status, _, _ = call(artifact_url, token=viewer)
    expect(denied_status, 404, "Cross-user artifact access")

    # A non-registered domain operation exercises safe processor failure finalization.
    failed_body = {"areaId": area["id"], "parameterVersion": "failure-probe-v1", "parameters": {}}
    status, failed_receipt, _ = call(FRONTEND + "/api/v1/water/analyses", "POST", analyst, failed_body,
                                     {"Idempotency-Key": idem + "-failure"})
    expect(status, 202, "Unsupported domain operation failure probe submission")
    failed_job = None
    for _ in range(90):
        status, failed_job, _ = call(FRONTEND + "/api/v1/jobs/" + failed_receipt["jobId"], token=analyst)
        if failed_job.get("state") in ("FAILED", "SUCCEEDED"):
            break
        time.sleep(1)
    if not failed_job or failed_job["state"] != "FAILED":
        raise RuntimeError("Unsupported processor operation did not fail the job safely")

    print("OIDC analyst/viewer roles, AOI validation, same-origin frontend API, idempotency, diagnostic execution, result/evidence/artifact persistence, checksum, authorization, and safe processor failure: PASS")
    print(f"Diagnostic job state: {job['state']}; output bytes: {len(artifact)}; finding count: {len(collection['features'])}; invalid AOI rejected with HTTP {invalid_status}")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        print(f"E2E diagnostic failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
