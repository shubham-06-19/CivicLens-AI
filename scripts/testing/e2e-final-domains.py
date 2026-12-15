#!/usr/bin/env python3
"""Exercise the three final domains against the local authenticated stack."""
import base64
import hashlib
import importlib.util
import json
import secrets
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("batch2", ROOT / "scripts/testing/e2e-batch2.py")
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)
api = batch.api


def call(token, path, body=None, key=None, expected=200):
    status, content, _ = api.api(token, path, body, key)
    if status != expected:
        raise RuntimeError(f"{path.split('?')[0]} returned HTTP {status}, expected {expected}")
    return json.loads(content) if content else None


def request(token, path, body=None, method="POST", headers=None, expected=200):
    h = {"Authorization": "Bearer " + token, **(headers or {})}
    if isinstance(body, dict):
        body = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    status, content, _ = api.http(urllib.request.build_opener(), api.FRONTEND + "/api/v1" + path, body, h, method)
    if status != expected:
        raise RuntimeError(f"{path} returned HTTP {status}, expected {expected}")
    return json.loads(content) if content else None


def grant_reviewer(credentials, username):
    form = urllib.parse.urlencode({"grant_type": "password", "client_id": "admin-cli",
        "username": credentials.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
        "password": credentials["KEYCLOAK_ADMIN_PASSWORD"]}).encode()
    status, body, _ = api.http(urllib.request.build_opener(),
        "http://localhost:8180/realms/master/protocol/openid-connect/token", form,
        {"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        raise RuntimeError("Local identity administration unavailable")
    token = json.loads(body)["access_token"]
    realm = "/admin/realms/civiclens"
    users = batch.admin_request(token, realm + "/users?" + urllib.parse.urlencode({"username": username, "exact": "true"}))
    role = batch.admin_request(token, realm + "/roles/reviewer")
    path = realm + "/users/" + users[0]["id"] + "/role-mappings/realm"
    added = not any(r["id"] == role["id"] for r in batch.admin_request(token, path))
    if added:
        batch.admin_request(token, path, "POST", [role])
    return lambda: batch.admin_request(token, path, "DELETE", [role]) if added else None


def artifact(token, path):
    status, data, headers = api.api(token, path)
    if status != 200 or hashlib.sha256(data).hexdigest() != headers.get("X-Content-SHA256") or len(data) != int(headers.get("Content-Length", -1)):
        raise RuntimeError("Artifact integrity failed: " + path)
    return data


def check_findings(token, area, domain):
    findings = call(token, "/areas/" + area + "/findings")["features"]
    selected = [f for f in findings if f["properties"].get("domain") == domain]
    if not selected:
        raise RuntimeError(domain + " finding missing")
    finding = call(token, "/findings/" + selected[0]["id"])
    evidence = [call(token, "/evidence/" + p["evidenceId"]) for p in finding["provenance"]]
    if not any(e.get("sourceObservationId") for e in evidence) or not any(e.get("artifactId") for e in evidence):
        raise RuntimeError(domain + " source or artifact evidence missing")
    for e in evidence:
        if e.get("artifactId"):
            artifact(token, "/artifacts/" + e["artifactId"] + "/content")
    return finding


def education_workflow(analyst, viewer, area, credentials):
    facility = call(analyst, "/education/facilities", {"areaId": area, "name": "Classroom example",
        "declaredConditions": "Classroom furniture and windows listed for review"})["id"]
    request(analyst, "/education/facilities/" + facility + "/reviewers", {"subject": credentials["DEV_VIEWER_USERNAME"]})
    image = (ROOT / "experiments/education/output/empty-classroom.jpg").read_bytes()
    manifest = json.loads((ROOT / "experiments/education/source-manifest.json").read_text())
    if hashlib.sha256(image).hexdigest() != manifest["retrievedSha256"]:
        raise RuntimeError("Education source checksum mismatch")
    metadata = {"category": "CLASSROOM", "viewpoint": "example", "capturedAt": "2019-01-18T08:38:55Z",
        "sourceUrl": manifest["source"], "attribution": manifest["creator"] + " | " + manifest["source"] + " | Source capture clock 2019-01-18 08:38:55, timezone unknown; UTC used as an encoding assumption",
        "license": "CC0-1.0", "authorizationBasis": "CC0 public photograph, visually reviewed",
        "facilityOnlyAuthorized": True}
    encoded = base64.urlsafe_b64encode(json.dumps(metadata).encode()).decode().rstrip("=")
    photo = request(analyst, "/education/facilities/" + facility + "/photos", image,
        headers={"Content-Type": "application/octet-stream", "X-Education-Metadata": encoded})["id"]
    request(viewer, "/education/photos/" + photo + "/privacy-review", {"state": "APPROVED", "noPeopleConfirmed": True})
    result = request(analyst, "/education/photos/" + photo + "/inspections",
                     headers={"Idempotency-Key": "final-" + secrets.token_hex(12)})
    batch.wait_job(analyst, result["jobId"])
    request(viewer, "/education/inspections/" + result["jobId"] + "/reviews", {
        "disposition": "UNCERTAIN", "candidates": [], "declaredComparison": "UNASSESSED",
        "reason": "No structural or compliance claim from this photograph", "expectedVersion": 0})
    inspections = call(analyst, "/education/facilities/" + facility + "/inspections")
    inspection = next(i for i in inspections if i["jobId"] == result["jobId"])
    if inspection["reviews"][0]["version"] != 1 or inspection["result"]["embedding_model"]["status"] != "VERIFIED":
        raise RuntimeError("Education review or embedding missing")
    check_findings(analyst, area, "education")
    api.json_api(viewer, "/jobs/" + result["jobId"], expected=404)
    print("Education PASS", json.dumps({"job": result["jobId"], "facility": facility}), flush=True)



    return result["jobId"], facility


def main():
    credentials = api.env()
    if len(sys.argv) == 2 and sys.argv[1] == "--verify-artifacts":
        analyst = batch.login(credentials)
        viewer = batch.login({"DEV_ANALYST_USERNAME": credentials["DEV_VIEWER_USERNAME"],
                              "DEV_ANALYST_PASSWORD": credentials["DEV_VIEWER_PASSWORD"]})
        counts = {}
        for line in sys.stdin:
            job, artifact_id, digest, size = line.strip().split("|")
            path = "/artifacts/" + artifact_id + "/content"
            content = artifact(analyst, path)
            if hashlib.sha256(content).hexdigest() != digest or len(content) != int(size):
                raise RuntimeError("Stored artifact metadata mismatch")
            api.json_api(viewer, path, expected=404)
            counts[job] = counts.get(job, 0) + 1
        if not counts:
            raise RuntimeError("No artifact records supplied")
        print("All artifact checks PASS", json.dumps(counts), flush=True)
        return
    if len(sys.argv) == 3 and sys.argv[1] == "--education-only":
        revoke = grant_reviewer(credentials, credentials["DEV_VIEWER_USERNAME"])
        try:
            analyst = batch.login(credentials)
            viewer = batch.login({"DEV_ANALYST_USERNAME": credentials["DEV_VIEWER_USERNAME"],
                                  "DEV_ANALYST_PASSWORD": credentials["DEV_VIEWER_PASSWORD"]})
            education_workflow(analyst, viewer, sys.argv[2], credentials)
        finally:
            revoke()
        return
    if len(sys.argv) == 3 and sys.argv[1] == "--verify-existing":
        analyst = batch.login(credentials)
        viewer = batch.login({"DEV_ANALYST_USERNAME": credentials["DEV_VIEWER_USERNAME"],
                              "DEV_ANALYST_PASSWORD": credentials["DEV_VIEWER_PASSWORD"]})
        for domain in ("sanitation", "education", "development"):
            finding = check_findings(analyst, sys.argv[2], domain)
            api.json_api(viewer, "/findings/" + finding["id"], expected=404)
            for p in finding["provenance"]:
                evidence = call(analyst, "/evidence/" + p["evidenceId"])
                if evidence.get("artifactId"):
                    api.json_api(viewer, "/artifacts/" + evidence["artifactId"] + "/content", expected=404)
            print(domain + " evidence and artifact integrity PASS", flush=True)
        request(analyst, "/education/analyses", {"areaId": sys.argv[2], "parameters": {}},
                headers={"Idempotency-Key": "boundary-" + secrets.token_hex(12)}, expected=422)
        answer = call(analyst, "/intelligence/queries", {
            "question": "Summarize sanitation, education and development", "areaId": sys.argv[2]})
        if answer["abstained"] or {c["domain"] for c in answer["citations"]} != {"sanitation", "education", "development"}:
            raise RuntimeError("Grounded cross-domain citations missing")
        print("Intelligence and submission boundary PASS", json.dumps({"query": answer["id"]}), flush=True)
        return
    revokes = []
    try:
        for key in ("DEV_ANALYST_USERNAME", "DEV_VIEWER_USERNAME"):
            revokes.append(grant_reviewer(credentials, credentials[key]))
        analyst = batch.login(credentials)
        viewer = batch.login({"DEV_ANALYST_USERNAME": credentials["DEV_VIEWER_USERNAME"],
                              "DEV_ANALYST_PASSWORD": credentials["DEV_VIEWER_PASSWORD"]})
        area = call(analyst, "/areas", {"name": "Final integration Powai",
            "geometry": api.polygon(72.90, 19.115, 72.925, 19.14)})["id"]
        item = json.loads((ROOT / "experiments/sanitation/source-manifest.json").read_text())["images"][0]
        image = (ROOT / "experiments/vision/output/roads/images" / (item["image_id"] + ".jpg")).read_bytes()
        if hashlib.sha256(image).hexdigest() != item["sha256"]:
            raise RuntimeError("Sanitation source checksum mismatch")
        metadata = {"areaId": area, "capturedAt": item["captured_at"], "longitude": item["longitude"],
            "latitude": item["latitude"], "authorizedNoPeople": True,
            "authorizationBasis": "CC BY-SA 4.0 licensed Mapillary example", "attribution": item["attribution"]}
        encoded = base64.urlsafe_b64encode(json.dumps(metadata).encode()).decode().rstrip("=")
        headers = {"Content-Type": "application/octet-stream", "X-Sanitation-Metadata": encoded,
                   "Idempotency-Key": "final-" + secrets.token_hex(12)}
        receipt = request(analyst, "/sanitation/observations", image, headers=headers, expected=202)
        replay = request(analyst, "/sanitation/observations", image, headers=headers, expected=202)
        if replay["runId"] != receipt["runId"]:
            raise RuntimeError("Sanitation idempotency failed")
        batch.wait_job(analyst, receipt["jobId"])
        observation = call(analyst, "/sanitation/runs/" + receipt["runId"])["observations"][0]
        if observation["details"]["model"]["status"] != "VERIFIED":
            raise RuntimeError("Sanitation embedding unavailable")
        base = "/sanitation/observations/" + observation["id"]
        artifact(analyst, base + "/artifacts/" + observation["imageId"])
        api.json_api(viewer, base, expected=404)
        request(analyst, base + "/reviews", {"status": "UNCERTAIN", "candidates": [],
            "expectedVersion": 0, "reason": "No waste claim from this source image"})
        if call(analyst, base)["reviews"][0]["version"] != 1:
            raise RuntimeError("Sanitation review not persisted")
        check_findings(analyst, area, "sanitation")
        print("Sanitation PASS", json.dumps({"job": receipt["jobId"], "area": area}), flush=True)

        education_workflow(analyst, viewer, area, credentials)

        project = call(analyst, "/development/projects", {"areaId": area, "name": "Powai spectral example"})["id"]
        milestone = call(analyst, "/development/projects/" + project + "/milestones", {
            "name": "Declared observation interval", "targetDate": "2025-03-18", "notes": "Illustrative declaration"})["id"]
        dev = call(analyst, "/development/analyses", {"projectId": project, "baselineDate": "2025-03-12",
            "eventDate": "2025-03-22", "threshold": 0.1, "maxCloudCover": 20, "milestoneId": milestone},
            "final-" + secrets.token_hex(12), expected=202)
        print("Development submitted", dev["jobId"], flush=True)
        batch.wait_job(analyst, dev["jobId"])
        detail = call(analyst, "/development/analyses/" + dev["jobId"])
        if detail["summary"]["status"] != "EXPLORATORY_ONLY" or not detail["artifacts"]:
            raise RuntimeError("Development result missing")
        for ref in detail["artifacts"]:
            artifact(analyst, "/artifacts/" + ref["id"] + "/content")
        request(analyst, "/development/analyses/" + dev["jobId"] + "/review", {
            "status": "UNCERTAIN", "notes": "Spectral change requires independent review", "expectedVersion": 0}, method="PUT")
        if call(analyst, "/development/analyses/" + dev["jobId"])["reviews"][0]["version"] != 1:
            raise RuntimeError("Development review not persisted")
        check_findings(analyst, area, "development")
        api.json_api(viewer, "/development/analyses/" + dev["jobId"], expected=404)
        answer = call(analyst, "/intelligence/queries", {"question": "Summarize sanitation, education and development",
            "areaId": area})
        if answer["abstained"] or {c["domain"] for c in answer["citations"]} != {"sanitation", "education", "development"}:
            raise RuntimeError("Grounded cross-domain citations missing")
        print("Development PASS", json.dumps({"job": dev["jobId"], "artifacts": len(detail["artifacts"]),
              "coverage": detail["summary"]["common_valid_coverage_percent"]}), flush=True)
        print("Intelligence PASS", json.dumps({"query": answer["id"], "citations": len(answer["citations"])}), flush=True)
    finally:
        for revoke in reversed(revokes):
            revoke()


if __name__ == "__main__":
    main()
