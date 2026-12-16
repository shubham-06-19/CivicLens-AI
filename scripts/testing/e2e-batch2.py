#!/usr/bin/env python3
"""Exercise Batch 2 against the local stack using attributed, existing images."""
import argparse
import base64
import hashlib
import importlib.util
import json
import secrets
import time
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("batch1", ROOT / "scripts/testing/e2e-batch1.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def login(credentials):
    class LocalPolicy(api.DefaultCookiePolicy):
        def return_ok_secure(self, cookie, request):
            return super().return_ok_secure(cookie, request) or urllib.parse.urlsplit(request.get_full_url()).hostname == "localhost"
    opener = urllib.request.build_opener(api.NoRedirect(), urllib.request.HTTPCookieProcessor(CookieJar(LocalPolicy())))
    return api.pkce_login(opener, api.FRONTEND, credentials)


def admin_request(token, path, method="GET", body=None):
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    status, content, _ = api.http(urllib.request.build_opener(), api.ISSUER.split("/realms/")[0] + path,
                                  json.dumps(body).encode() if body is not None else None, headers, method)
    if status not in (200, 201, 204):
        raise RuntimeError("Local role setup returned HTTP " + str(status))
    return json.loads(content) if content else None


def admin_token(credentials):
    data = urllib.parse.urlencode({"grant_type": "password", "client_id": "admin-cli",
        "username": credentials.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
        "password": credentials["KEYCLOAK_ADMIN_PASSWORD"]}).encode()
    status, content, _ = api.http(urllib.request.build_opener(), "http://localhost:8180/realms/master/protocol/openid-connect/token",
                                   data, {"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        raise RuntimeError("Local admin authentication failed")
    return json.loads(content)["access_token"]


def reviewer_grant(credentials, username=None):
    token = admin_token(credentials)
    realm = "/admin/realms/civiclens"
    users = admin_request(token, realm + "/users?" + urllib.parse.urlencode({
        "username": username or credentials["DEV_ANALYST_USERNAME"], "exact": "true"}))
    user = users[0]["id"]
    role = admin_request(token, realm + "/roles/reviewer")
    path = realm + "/users/" + user + "/role-mappings/realm"
    existing = admin_request(token, path)
    added = not any(r["id"] == role["id"] for r in existing)
    if added:
        admin_request(token, path, "POST", [role])
    # Long-running inference can outlive the administrative access token.
    return lambda: admin_request(admin_token(credentials), path, "DELETE", [role]) if added else None


def wait_job(token, job_id):
    deadline = time.monotonic() + 360
    while time.monotonic() < deadline:
        job = api.json_api(token, "/jobs/" + job_id)
        if job["state"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            if job["state"] != "SUCCEEDED":
                raise RuntimeError("Job " + job_id + " ended " + job["state"] + " " + str(job.get("error")))
            return
        time.sleep(3)
    raise RuntimeError("Job timed out: " + job_id)


def checked_artifact(token, artifact_id, path=None):
    status, content, headers = api.api(token, path or "/artifacts/" + artifact_id + "/content")
    if status != 200 or hashlib.sha256(content).hexdigest() != headers.get("X-Content-SHA256") or len(content) != int(headers.get("Content-Length", -1)):
        raise RuntimeError("Artifact integrity check failed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reuse-nutrition", nargs=2, metavar=("AREA_ID", "OBSERVATION_ID"))
    parser.add_argument("--reuse-roads", nargs=2, metavar=("AREA_ID", "JOB_ID"))
    args = parser.parse_args()
    credentials = api.env()
    revoke = reviewer_grant(credentials)
    try:
        analyst = login(credentials)
        viewer = login({"DEV_ANALYST_USERNAME": credentials["DEV_VIEWER_USERNAME"],
                        "DEV_ANALYST_PASSWORD": credentials["DEV_VIEWER_PASSWORD"]})
        if args.reuse_nutrition:
            area = {"id": args.reuse_nutrition[0]}
            last = api.json_api(analyst, "/nutrition/observations/" + args.reuse_nutrition[1])
            receipts = [{"jobId": last["jobId"]}]
        else:
            area = api.json_api(analyst, "/areas", {"name": "Batch 2 nutrition acceptance",
                "geometry": api.polygon(72.90, 19.12, 72.901, 19.121)}, expected=200)
            institution = api.json_api(analyst, "/nutrition/institutions", {
                "areaId": area["id"], "name": "Batch 2 validation institution"}, expected=200)
            manifest = json.loads((ROOT / "experiments/nutrition/source-manifest.json").read_text())["validation_images"]
            receipts = []
            for index in (0, 1, 0):
                item = manifest[index]
                content = (ROOT / "experiments/nutrition/output" / item["file"]).read_bytes()
                if hashlib.sha256(content).hexdigest() != item["sha256"]:
                    raise RuntimeError("Food source checksum mismatch")
                meta = {"institutionId": institution["id"], "serviceDate": "2025-03-12",
                        "declaredMenu": ["Rice", "Paratha", "Dal"], "foodOnlyConfirmed": True,
                        "authorizationBasis": "CC BY-SA 4.0 public food photograph",
                        "attribution": item["author"] + " | " + item["source"] + " | " + item["license_url"]}
                headers = {"Content-Type": "application/octet-stream",
                           "X-Nutrition-Metadata": base64.urlsafe_b64encode(json.dumps(meta).encode()).decode().rstrip("="),
                           "Idempotency-Key": "batch2-" + secrets.token_hex(12)}
                status, body, _ = api.http(urllib.request.build_opener(), api.FRONTEND + "/api/v1/nutrition/observations",
                    content, {**headers, "Authorization": "Bearer " + analyst}, "POST")
                if status != 202:
                    raise RuntimeError("Nutrition submission returned HTTP " + str(status))
                receipt = json.loads(body)
                wait_job(analyst, receipt["jobId"])
                receipts.append(receipt)
            last = api.json_api(analyst, "/nutrition/observations/" + receipts[-1]["id"])
        if last["analysis"]["embedding_model"]["status"] != "VERIFIED" or not any(x["exact"] for x in last["duplicateAlerts"]):
            raise RuntimeError("Nutrition embedding or duplicate check failed")
        if last["analysis"]["recognition_status"] != "HUMAN_REVIEW_REQUIRED":
            raise RuntimeError("Nutrition must abstain from food recognition")
        review = last["reviews"][0] if last.get("reviews") else api.json_api(analyst, "/nutrition/observations/" + last["id"] + "/reviews",
            {"disposition": "CORRECT", "visibleItems": ["Rice", "Paratha"], "reason": "Visible rice and flatbread in the attributed example; other items require review."}, expected=200)
        if review["comparison"]["notObserved"] != ["Dal"]:
            raise RuntimeError("Menu comparison mismatch")
        api.json_api(analyst, "/nutrition/observations/" + last["id"] + "/similar")
        nutrition_findings = api.json_api(analyst, "/areas/" + area["id"] + "/findings")["features"]
        if not any(f["properties"].get("domain") == "nutrition" for f in nutrition_findings):
            raise RuntimeError("Nutrition finding missing")
        for artifact in last["artifacts"]:
            checked_artifact(analyst, artifact["id"], "/nutrition/observations/" + last["id"] + "/artifacts/" + artifact["id"])
        denied, _, _ = api.api(viewer, "/nutrition/observations/" + last["id"])
        if denied != 404:
            raise RuntimeError("Nutrition cross-user access was not denied")
        print("Nutrition PASS", json.dumps({"jobs": [r["jobId"] for r in receipts], "area": area["id"],
              "artifacts": len(last["artifacts"]), "embedding": "VERIFIED", "duplicate": True, "review": True}), flush=True)

        source = json.loads((ROOT / "experiments/vision/output/roads/acquisition-manifest.json").read_text())
        points = source["images"]
        box = [min(x["longitude"] for x in points)-0.001, min(x["latitude"] for x in points)-0.001,
               max(x["longitude"] for x in points)+0.001, max(x["latitude"] for x in points)+0.001]
        if args.reuse_roads:
            road_area = {"id": args.reuse_roads[0]}
            accepted = {"jobId": args.reuse_roads[1]}
        else:
            road_area = api.json_api(analyst, "/areas", {"name": "Batch 2 roads acceptance", "geometry": api.polygon(*box)}, expected=200)
            accepted = api.json_api(analyst, "/roads/analyses", {"areaId": road_area["id"], "startDate": "2015-01-01",
                "endDate": "2022-12-31", "sourceMode": "CACHE", "maxImages": 20}, "batch2-" + secrets.token_hex(12), 202)
            wait_job(analyst, accepted["jobId"])
        roads = api.json_api(analyst, "/roads/analyses/" + accepted["jobId"])
        if len(roads["observations"]) != 20 or roads["summary"]["visual_similarity"]["status"] != "VERIFIED":
            raise RuntimeError("Roads imagery or embeddings missing")
        for observation in roads["observations"]:
            item = observation["observation"]
            if not all(item.get(k) for k in ("captured_at", "attribution", "source_url", "sha256", "quality")):
                raise RuntimeError("Road provenance missing")
            checked_artifact(analyst, observation["artifactId"])
        # This image visibly contains a pavement seam. Mark it for review as a candidate.
        marked = next(o for o in roads["observations"] if o["observation"]["image_id"] == "224577272434527")
        endpoint = "/roads/observations/" + marked["findingId"] + "/review"
        candidate = {"status": "CANDIDATE", "expectedVersion": 0, "candidates": [
            {"type": "SURFACE_DETERIORATION", "box": {"x": 0.70, "y": 0.05, "width": 0.08, "height": 0.45}, "confidence": None}]}
        if not marked.get("review"):
            status, body, _ = api.http(urllib.request.build_opener(), api.FRONTEND + "/api/v1" + endpoint,
                json.dumps(candidate).encode(), {"Authorization": "Bearer " + analyst, "Content-Type": "application/json"}, "PUT")
            if status != 200 or json.loads(body)["version"] != 1:
                raise RuntimeError("Road candidate review failed, HTTP " + str(status))
        persisted = api.json_api(analyst, "/roads/analyses/" + accepted["jobId"])
        review = next(o["review"] for o in persisted["observations"] if o["findingId"] == marked["findingId"])
        if review["version"] != 1 or review["candidates"][0]["box"] != candidate["candidates"][0]["box"]:
            raise RuntimeError("Road review version or bounding box was not persisted")
        status, _, _ = api.http(urllib.request.build_opener(), api.FRONTEND + "/api/v1" + endpoint,
            json.dumps(candidate).encode(), {"Authorization": "Bearer " + analyst, "Content-Type": "application/json"}, "PUT")
        if status != 409:
            raise RuntimeError("Stale road review was not rejected")
        denied, _, _ = api.api(viewer, "/roads/analyses/" + accepted["jobId"])
        if denied != 404:
            raise RuntimeError("Road cross-user access was not denied")
        denied, _, _ = api.api(viewer, "/artifacts/" + marked["artifactId"] + "/content")
        if denied != 404:
            raise RuntimeError("Road artifact cross-user access was not denied")
        print("Roads PASS", json.dumps({"job": accepted["jobId"], "area": road_area["id"], "images": 20,
              "artifacts": 21, "embedding": "VERIFIED", "reviewVersion": 1}), flush=True)

        old = {"water": "f0644051-9bf9-428e-a536-df06dbfa2438", "flood": "beba9962-100e-419d-92dd-81463467ced2",
               "heat": "562c051a-bc2b-40ae-a0ee-428111b8efb6", "atmosphere": "ded0397b-2096-4491-ae20-8cf34dfbfdd2"}
        queries = [("Summarize water, flood, heat and atmosphere", list(old.values())),
                   ("Summarize nutrition and roads", [area["id"], road_area["id"]])]
        for question, ids in queries:
            answer = api.json_api(analyst, "/intelligence/queries", {"question": question, "areaId": ids[0], "additionalAreaIds": ids[1:]})
            if answer["abstained"] or len(answer["citations"]) != len(ids):
                raise RuntimeError("Grounded query missing citations: " + question)
            status, report, _ = api.api(analyst, "/intelligence/queries/" + answer["id"] + "/report")
            if "water" in question:
                citation = next(c for c in answer["citations"] if c["domain"] == "water")
                finding = api.json_api(analyst, "/findings/" + citation["findingId"])
                number = finding["values"]["summary"]["water_area_m2"]
                formatted = format(number, ".4f").rstrip("0").rstrip(".")
                if formatted + " m²" not in answer["answer"]:
                    raise RuntimeError("Water answer differs from stored finding")
            if status != 200 or not report:
                raise RuntimeError("Report download failed")
            denied, _, _ = api.api(viewer, "/intelligence/queries/" + answer["id"] + "/report")
            if denied != 404:
                raise RuntimeError("Report access was not denied")
            print("Intelligence PASS", json.dumps({"query": answer["id"], "mode": answer["mode"],
                  "citations": len(answer["citations"]), "inferenceMs": answer["inferenceMs"]}), flush=True)
        abstain = api.json_api(analyst, "/intelligence/queries", {"question": "Predict flood risk", "areaId": old["flood"]})
        if not abstain["abstained"]:
            raise RuntimeError("Unsupported query did not abstain")
        print("Intelligence abstention PASS", flush=True)
    finally:
        revoke()


if __name__ == "__main__":
    main()
