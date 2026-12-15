"""Idempotently provision local development identities; never prints secrets."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ["KEYCLOAK_BASE_URL"].rstrip("/")
REALM = "civiclens"


def frontend_origins():
    values = os.getenv("FRONTEND_PUBLIC_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    origins = []
    for value in values:
        origin = value.strip()
        parsed = urllib.parse.urlsplit(origin)
        if (not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment
                or "*" in origin or parsed.scheme not in ("http", "https")
                or (parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1"))):
            raise RuntimeError("Frontend public origins must be explicit HTTPS origins or local HTTP origins")
        if origin not in origins:
            origins.append(origin)
    return origins


def configure_frontend_client(token):
    status, clients, _ = request(f"/admin/realms/{REALM}/clients?clientId=civiclens-frontend", token=token)
    if status != 200 or not clients:
        raise RuntimeError(f"Frontend client lookup failed ({status})")
    client = clients[0]
    origins = frontend_origins()
    attributes = dict(client.get("attributes") or {})
    attributes.update({"pkce.code.challenge.method": "S256",
                       "post.logout.redirect.uris": "##".join(origin + "/" for origin in origins)})
    updated = {**client, "publicClient": True, "standardFlowEnabled": True,
               "redirectUris": [origin + "/auth/callback" for origin in origins],
               "webOrigins": origins, "attributes": attributes}
    status, _, _ = request(f"/admin/realms/{REALM}/clients/{client['id']}", updated, token=token, method="PUT")
    if status != 204:
        raise RuntimeError(f"Frontend client configuration failed ({status})")


def request(path, data=None, token=None, method=None, form=False):
    body = None if data is None else (urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode())
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None, response.headers
    except urllib.error.HTTPError as exc:
        return exc.code, None, exc.headers


def admin_token():
    for _ in range(30):
        try:
            status, body, _ = request("/realms/master/protocol/openid-connect/token", {
                "grant_type": "password", "client_id": "admin-cli",
                "username": os.environ["KEYCLOAK_ADMIN_USERNAME"],
                "password": os.environ["KEYCLOAK_ADMIN_PASSWORD"],
            }, form=True)
            if status == 200:
                return body["access_token"]
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Keycloak admin authentication did not become ready")


def create_user(token, username, password, role):
    user_profile = {
        "username": username, "enabled": True, "emailVerified": True,
        "firstName": "CivicLens", "lastName": role.title(),
        "email": username + "@example.test",
    }
    path = f"/admin/realms/{REALM}/users?username={urllib.parse.quote(username)}&exact=true"
    status, users, _ = request(path, token=token)
    if status != 200:
        raise RuntimeError(f"User lookup failed ({status})")
    if users:
        user_id = users[0]["id"]
    else:
        status, _, headers = request(f"/admin/realms/{REALM}/users", user_profile, token=token, method="POST")
        if status != 201:
            raise RuntimeError(f"User creation failed ({status})")
        location = headers.get("Location", "")
        user_id = location.rsplit("/", 1)[-1]
    status, _, _ = request(f"/admin/realms/{REALM}/users/{user_id}", user_profile, token=token, method="PUT")
    if status != 204:
        raise RuntimeError(f"Development profile setup failed ({status})")
    status, _, _ = request(f"/admin/realms/{REALM}/users/{user_id}/reset-password", {
        "type": "password", "value": password, "temporary": False,
    }, token=token, method="PUT")
    if status != 204:
        raise RuntimeError(f"Development password setup failed ({status})")
    status, roles, _ = request(f"/admin/realms/{REALM}/roles/{role}", token=token)
    if status != 200:
        raise RuntimeError(f"Role lookup failed ({status})")
    status, _, _ = request(f"/admin/realms/{REALM}/users/{user_id}/role-mappings/realm", [roles], token=token, method="POST")
    if status not in (204, 409):
        raise RuntimeError(f"Role assignment failed ({status})")


def main():
    token = admin_token()
    # Realm imports do not update existing realms; reconcile the persisted client too.
    configure_frontend_client(token)
    client_id = "civiclens-backend"
    status, clients, _ = request(f"/admin/realms/{REALM}/clients?clientId={client_id}", token=token)
    if status != 200 or not clients:
        raise RuntimeError(f"Processor client lookup failed ({status})")
    internal_id = clients[0]["id"]
    status, _, _ = request(f"/admin/realms/{REALM}/clients/{internal_id}", {
        **clients[0], "secret": os.environ["PROCESSOR_CLIENT_SECRET"]
    }, token=token, method="PUT")
    if status not in (204,):
        raise RuntimeError(f"Processor client configuration failed ({status})")
    status, scopes, _ = request(f"/admin/realms/{REALM}/client-scopes?search=roles-flat", token=token)
    if status != 200 or not scopes:
        raise RuntimeError(f"Local roles scope lookup failed ({status})")
    scope_id = next((scope["id"] for scope in scopes if scope["name"] == "roles-flat"), None)
    if scope_id is None:
        raise RuntimeError("Local roles scope was not found")
    mapper = {
        "name": "local username as stable subject", "protocol": "openid-connect",
        "protocolMapper": "oidc-usermodel-property-mapper", "consentRequired": False,
        "config": {"user.attribute": "username", "claim.name": "civiclens_subject",
                   "jsonType.label": "String", "id.token.claim": "true",
                   "access.token.claim": "true", "userinfo.token.claim": "false"},
    }
    status, mappers, _ = request(f"/admin/realms/{REALM}/client-scopes/{scope_id}/protocol-mappers/models", token=token)
    if status != 200:
        raise RuntimeError(f"Local identity mapper lookup failed ({status})")
    existing = next((item for item in mappers if item.get("name") == mapper["name"]), None)
    if existing:
        status = 204  # Imported realm already carries the frozen mapper definition.
    else:
        status, _, _ = request(f"/admin/realms/{REALM}/client-scopes/{scope_id}/protocol-mappers/models", mapper, token=token, method="POST")
    if status not in (201, 204):
        raise RuntimeError(f"Local identity mapper configuration failed ({status})")

    status, scopes, _ = request(f"/admin/realms/{REALM}/client-scopes?search=audience-processor", token=token)
    if status != 200:
        raise RuntimeError(f"Processor audience scope lookup failed ({status})")
    audience_scope_id = next((scope["id"] for scope in scopes if scope["name"] == "audience-processor"), None)
    if audience_scope_id is None:
        raise RuntimeError("Processor audience scope was not found")
    audience_mapper = {
        "name": "CivicLens processor audience", "protocol": "openid-connect",
        "protocolMapper": "oidc-audience-mapper", "consentRequired": False,
        "config": {"included.custom.audience": "civiclens-processor", "id.token.claim": "false",
                   "access.token.claim": "true", "userinfo.token.claim": "false"},
    }
    status, audience_mappers, _ = request(
        f"/admin/realms/{REALM}/client-scopes/{audience_scope_id}/protocol-mappers/models", token=token)
    if status != 200:
        raise RuntimeError(f"Processor audience mapper lookup failed ({status})")
    existing = next((item for item in audience_mappers if item.get("name") == audience_mapper["name"]), None)
    if existing and existing.get("config") != audience_mapper["config"]:
        status, _, _ = request(
            f"/admin/realms/{REALM}/client-scopes/{audience_scope_id}/protocol-mappers/models/{existing['id']}",
            token=token, method="DELETE")
        if status != 204:
            raise RuntimeError(f"Processor audience mapper replacement failed ({status})")
        existing = None
    if existing is None:
        status, _, _ = request(
            f"/admin/realms/{REALM}/client-scopes/{audience_scope_id}/protocol-mappers/models",
            audience_mapper, token=token, method="POST")
        if status not in (201, 204):
            raise RuntimeError(f"Processor audience mapper creation failed ({status})")

    create_user(token, os.environ["DEV_ANALYST_USERNAME"], os.environ["DEV_ANALYST_PASSWORD"], "analyst")
    create_user(token, os.environ["DEV_VIEWER_USERNAME"], os.environ["DEV_VIEWER_PASSWORD"], "viewer")
    print("Local OIDC clients and development users are ready.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Local OIDC bootstrap failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
