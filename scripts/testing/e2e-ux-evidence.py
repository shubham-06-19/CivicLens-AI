#!/usr/bin/env python3
"""Check persisted authorized domain evidence without downloading source imagery."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("batch", ROOT / "scripts/testing/e2e-batch2.py")
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)


def main():
    env = batch.api.env()
    owner = batch.login(env)
    viewer = batch.login({"DEV_ANALYST_USERNAME": env["DEV_VIEWER_USERNAME"],
                          "DEV_ANALYST_PASSWORD": env["DEV_VIEWER_PASSWORD"]})
    areas = batch.api.json_api(owner, "/intelligence/areas")
    domains = {"water", "flood", "heat", "atmosphere", "roads", "nutrition",
               "sanitation", "education", "development"}
    seen = set()
    for area in areas:
        collection = batch.api.json_api(owner, "/areas/" + area["id"] + "/findings?limit=100")
        for feature in collection["features"]:
            domain = feature["properties"].get("domain")
            if domain not in domains or domain in seen:
                continue
            finding = batch.api.json_api(owner, "/findings/" + feature["id"])
            job = batch.api.json_api(owner, "/jobs/" + finding["jobId"])
            if job["state"] != "SUCCEEDED":
                continue
            denied, _, _ = batch.api.api(viewer, "/findings/" + feature["id"])
            if denied not in (403, 404):
                raise RuntimeError("Cross-user finding access was not denied")
            checked = 0
            for source in finding.get("provenance", []):
                evidence = batch.api.json_api(owner, "/evidence/" + source["evidenceId"])
                if not evidence.get("artifactId"):
                    continue
                path = "/artifacts/" + evidence["artifactId"] + "/content"
                status, content, headers = batch.api.api(owner, path)
                if (status != 200 or hashlib.sha256(content).hexdigest() != headers.get("X-Content-SHA256")
                        or len(content) != int(headers.get("Content-Length", -1))):
                    raise RuntimeError("Artifact integrity verification failed for " + domain)
                denied, _, _ = batch.api.api(viewer, path)
                if denied not in (403, 404):
                    raise RuntimeError("Cross-user artifact access was not denied")
                checked += 1
            if not checked:
                raise RuntimeError("No artifact verified for " + domain)
            seen.add(domain)
            print(json.dumps({"domain": domain, "job": finding["jobId"],
                              "artifactsVerified": checked, "crossUserDenied": True}), flush=True)
    if seen != domains:
        raise RuntimeError("Missing domains: " + ",".join(sorted(domains - seen)))
    print("All nine persisted domain results verified; AI checked separately.")


if __name__ == "__main__":
    main()
