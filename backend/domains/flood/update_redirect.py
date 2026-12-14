"""Add the isolated Flood UI callback to the local public OIDC client."""
import json
import os
import urllib.parse
import urllib.request


def request(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=10) as response:
        return response.status, response.read()


def main():
    base = os.environ["KEYCLOAK_BASE_URL"].rstrip("/")
    redirect = os.environ["FRONTEND_REDIRECT_URI"]
    _, body = request(base + "/realms/master/protocol/openid-connect/token",
        urllib.parse.urlencode({"grant_type":"password", "client_id":"admin-cli",
            "username":os.environ["KEYCLOAK_ADMIN_USERNAME"], "password":os.environ["KEYCLOAK_ADMIN_PASSWORD"]}).encode(),
        {"Content-Type":"application/x-www-form-urlencoded"})
    token = json.loads(body)["access_token"]
    auth = {"Authorization":"Bearer " + token}
    _, realms = request(base + "/admin/realms/civiclens/clients?clientId=civiclens-frontend", headers=auth)
    clients = json.loads(realms)
    if len(clients) != 1:
        raise RuntimeError("local frontend OIDC client was not uniquely found")
    client_id = clients[0]["id"]
    _, raw = request(base + "/admin/realms/civiclens/clients/" + urllib.parse.quote(client_id), headers=auth)
    client = json.loads(raw)
    redirects = set(client.get("redirectUris") or [])
    origins = set(client.get("webOrigins") or [])
    redirects.add(redirect)
    origins.add("http://localhost:5273")
    client["redirectUris"] = sorted(redirects)
    client["webOrigins"] = sorted(origins)
    request(base + "/admin/realms/civiclens/clients/" + urllib.parse.quote(client_id),
        json.dumps(client).encode(), {**auth, "Content-Type":"application/json"}, "PUT")
    print("Flood UI OIDC redirect configured")


if __name__ == "__main__":
    main()
