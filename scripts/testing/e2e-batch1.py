#!/usr/bin/env python3
"""Local PKCE and four-domain acceptance probe. Never print tokens or credentials."""
import base64
import argparse
import hashlib
from http.cookiejar import CookieJar, DefaultCookiePolicy
import json
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ISSUER = "http://localhost:8180/realms/civiclens"
FRONTEND = "http://localhost:5173"
ROUTES = ("/", "/water", "/flood", "/heat", "/atmosphere")
BASELINE = "E04_SAR_MRS_22MAY2024_143233755667_12533_STUC00ZTD_16054_6_DH_D_R_N27672_E095662"
EVENT = "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LoginForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.action = None
        self.hidden = {}
        self.in_form = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and attrs.get("id") == "kc-form-login":
            self.action, self.in_form = attrs.get("action"), True
        if self.in_form and tag == "input" and attrs.get("type") == "hidden" and attrs.get("name"):
            self.hidden[attrs["name"]] = attrs.get("value", "")

    def handle_endtag(self, tag):
        if tag == "form":
            self.in_form = False


def env():
    return dict(line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines()
                if "=" in line and not line.lstrip().startswith("#"))


def http(opener, url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with opener.open(req, timeout=60) as res:
            return res.status, res.read(), res.headers
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), exc.headers


def pkce_login(opener, origin, credentials):
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(24)
    callback = origin + "/auth/callback"
    query = urllib.parse.urlencode({"client_id": "civiclens-frontend", "response_type": "code",
        "scope": "openid", "redirect_uri": callback, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    status, body, headers = http(opener, ISSUER + "/protocol/openid-connect/auth?" + query)
    if status not in (200, 302, 303):
        raise RuntimeError(f"OIDC authorization request returned HTTP {status}")
    if status == 200:
        form = LoginForm()
        form.feed(body.decode())
        action = urllib.parse.urlsplit(form.action or "")
        if action.netloc != "localhost:8180" or not action.path.startswith("/realms/civiclens/"):
            raise RuntimeError("Unexpected identity login form")
        data = urllib.parse.urlencode({**form.hidden, "username": credentials["DEV_ANALYST_USERNAME"],
                                       "password": credentials["DEV_ANALYST_PASSWORD"]}).encode()
        status, login_body, headers = http(opener, form.action, data, {"Content-Type": "application/x-www-form-urlencoded"})
        if status not in (302, 303):
            message = login_body.decode(errors="replace").lower()
            category = next((s for s in ("cookie not found", "invalid username", "expired", "invalid parameter", "invalid request", "unexpected error") if s in message), "unclassified")
            raise RuntimeError(f"OIDC login form returned HTTP {status} ({category})")
    if status not in (302, 303) or not headers.get("Location", "").startswith(callback + "?"):
        raise RuntimeError(f"OIDC authorization failed (HTTP {status})")
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(headers["Location"]).query)
    if params.get("state") != [state] or not params.get("code"):
        error = params.get("error", ["none"])[0]
        safe_error = error if re.fullmatch(r"[a-z_]{1,40}", error) else "other"
        raise RuntimeError("OIDC callback invalid: state_matches={}, code_present={}, error={}".format(
            params.get("state") == [state], bool(params.get("code")), safe_error))
    data = urllib.parse.urlencode({"grant_type": "authorization_code", "client_id": "civiclens-frontend",
        "redirect_uri": callback, "code": params["code"][0], "code_verifier": verifier}).encode()
    status, body, _ = http(opener, ISSUER + "/protocol/openid-connect/token", data,
                           {"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        raise RuntimeError(f"PKCE token exchange failed (HTTP {status})")
    return json.loads(body)["access_token"]


def api(token, path, body=None, key=None):
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    if key:
        headers["Idempotency-Key"] = key
    status, content, response_headers = http(urllib.request.build_opener(), FRONTEND + "/api/v1" + path,
        json.dumps(body).encode() if body is not None else None, headers, "POST" if body is not None else "GET")
    return status, content, response_headers


def json_api(token, path, body=None, key=None, expected=200):
    status, content, _ = api(token, path, body, key)
    if status != expected:
        raise RuntimeError(f"API {path.split('?')[0]} returned HTTP {status}, expected {expected}")
    return json.loads(content)


def polygon(w, s, e, n):
    return {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}


def run(reused=None):
    reused = reused or {}
    # Keycloak marks session cookies Secure. Browsers permit them on localhost;
    # urllib does not, so mirror that behavior only for this fixed loopback probe.
    class LoopbackCookiePolicy(DefaultCookiePolicy):
        def return_ok_secure(self, cookie, request):
            return super().return_ok_secure(cookie, request) or urllib.parse.urlsplit(request.get_full_url()).hostname == "localhost"
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPCookieProcessor(CookieJar(LoopbackCookiePolicy())))
    credentials = env()
    token = None
    for origin in (FRONTEND, "http://127.0.0.1:5173"):
        for route in ROUTES:
            status, _, _ = http(urllib.request.build_opener(), origin + route)
            if status != 200:
                raise RuntimeError(f"Frontend route {route} returned HTTP {status}")
            token = pkce_login(opener, origin, credentials)
        print(f"PKCE callback and frontend routes: PASS ({origin})", flush=True)
    viewer_opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPCookieProcessor(CookieJar(LoopbackCookiePolicy())))
    viewer_token = pkce_login(viewer_opener, FRONTEND, {
        "DEV_ANALYST_USERNAME": credentials["DEV_VIEWER_USERNAME"],
        "DEV_ANALYST_PASSWORD": credentials["DEV_VIEWER_PASSWORD"],
    })
    areas = {}
    bounds = {"water": (72.895, 19.115, 72.925, 19.140), "heat": (72.895, 19.115, 72.925, 19.140),
              "flood": (94.85, 27.35, 94.98, 27.50), "atmosphere": (72.7, 18.9, 73.15, 19.25)}
    for domain, box in bounds.items():
        if domain in reused:
            areas[domain] = reused[domain][1]
            continue
        areas[domain] = json_api(token, "/areas", {"name": "Batch1 acceptance " + domain,
                                                 "geometry": polygon(*box)})["id"]
    requests = {
        "water": ("/water/analysis-requests", {"startDate": "2025-03-12", "endDate": "2025-03-22", "threshold": 0, "maxCloudCover": 20}),
        "flood": ("/flood/runs", {"baselineSceneId": BASELINE, "eventSceneId": EVENT, "incidenceToleranceDeg": 2,
            "speckleFilter": "median3-db", "waterThresholdOffsetDb": 0, "changePercentile": 95, "acquireBaseline": False}),
        "heat": ("/heat/analyses", {"parameterVersion": "heat-v1", "parameters": {"startDate": "2025-03-01", "endDate": "2025-03-12",
            "temperaturePercentile": 90, "vegetationPercentile": 25, "maximumUncertaintyK": 3,
            "maximumTemporalOffsetDays": 5, "maximumCloudPercent": 20, "acquire": False}}),
        "atmosphere": ("/atmosphere/analyses", {"product": "AEROSOL_OPTICAL_THICKNESS", "observationDate": "2025-10-17", "comparisonDate": "2025-10-01"}),
    }
    pending = {}
    for domain, (path, body) in requests.items():
        if domain in reused:
            pending[domain] = reused[domain][0]
            print(f"{domain}: reusing {pending[domain]}", flush=True)
            continue
        receipt = json_api(token, path, {**body, "areaId": areas[domain]}, "batch1-" + secrets.token_hex(12), 202)
        pending[domain] = receipt["jobId"]
        print(f"{domain}: submitted {receipt['jobId']}", flush=True)
    deadline = time.monotonic() + 360
    failures = []
    while pending and time.monotonic() < deadline:
        for domain, job_id in list(pending.items()):
            job = json_api(token, "/jobs/" + job_id)
            if job["state"] in ("FAILED", "CANCELLED"):
                print(f"{domain}: {job['state']} error={job.get('error')}", flush=True)
                failures.append(domain)
                del pending[domain]
            elif job["state"] == "SUCCEEDED":
                features = json_api(token, "/areas/" + areas[domain] + "/findings")["features"]
                matches = [f for f in features if f["properties"].get("domain") == domain]
                if not matches:
                    raise RuntimeError(domain + " finding missing")
                finding = json_api(token, "/findings/" + matches[0]["id"])
                if finding.get("jobId") != job_id or finding.get("status") != "exploratory":
                    raise RuntimeError(domain + " finding identity or scientific status mismatch")
                values = finding.get("values")
                if not isinstance(values, dict) or not isinstance(finding.get("uncertainty"), dict):
                    raise RuntimeError(domain + " finding JSON is not an object")
                # Check the fields consumed by each dashboard, not only job success.
                required = {"water": ("summary", "observations"), "flood": ("result",),
                            "heat": ("landsat", "sentinel2", "relative_hotspot"),
                            "atmosphere": ("statistics", "comparison")}[domain]
                if any(key not in values for key in required):
                    raise RuntimeError(domain + " dashboard result fields missing")
                if domain == "flood" and "analysis" not in values["result"]:
                    raise RuntimeError("Flood dashboard analysis missing")
                if domain == "water":
                    view = json_api(token, "/water/analysis-requests/" + job_id)
                    if view["state"] != "SUCCEEDED" or not any(a["name"] == "water-extent.geojson" for a in view["artifacts"]):
                        raise RuntimeError("Water dashboard projection missing")
                if domain == "flood":
                    view = json_api(token, "/flood/runs/" + job_id)
                    if not view["findings"] or "analysis" not in view["findings"][0]["properties"]:
                        raise RuntimeError("Flood dashboard projection missing")
                evidence = [json_api(token, "/evidence/" + p["evidenceId"]) for p in finding["provenance"]]
                artifacts = [e for e in evidence if e.get("artifactId")]
                if not artifacts:
                    raise RuntimeError(domain + " artifact evidence missing")
                for item in artifacts:
                    status, data, headers = api(token, "/artifacts/" + item["artifactId"] + "/content")
                    if (status != 200 or hashlib.sha256(data).hexdigest() != headers.get("X-Content-SHA256")
                            or len(data) != int(headers.get("Content-Length", -1))):
                        raise RuntimeError(domain + " artifact checksum failed")
                for path in ("/jobs/" + job_id, "/findings/" + finding["id"],
                             "/artifacts/" + artifacts[0]["artifactId"] + "/content"):
                    denied, _, _ = api(viewer_token, path)
                    if denied not in (403, 404):
                        raise RuntimeError(domain + " cross-user access was not denied")
                print(f"{domain}: SUCCEEDED; finding={finding['id']}; verified artifacts={len(artifacts)}", flush=True)
                del pending[domain]
        if pending:
            time.sleep(5)
    if pending or failures:
        raise RuntimeError("Domain acceptance incomplete: " + ", ".join([*failures, *pending]))
    print("Four-domain acceptance: PASS")


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--reuse-job", action="append", default=[], metavar="DOMAIN:JOB:AREA")
        args = parser.parse_args()
        reused = {}
        for entry in args.reuse_job:
            domain, job, area = entry.split(":")
            if domain not in ("water", "flood", "heat", "atmosphere"):
                parser.error("Unsupported reuse domain")
            reused[domain] = (job, area)
        run(reused)
    except Exception as exc:
        print(f"Acceptance failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
