import importlib.util
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parent
with patch.dict(os.environ, {"KEYCLOAK_BASE_URL": "http://keycloak:8080"}):
    spec = importlib.util.spec_from_file_location("keycloak_bootstrap", ROOT / "bootstrap.py")
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)


class FrontendClientTest(unittest.TestCase):
    def test_reconciles_persisted_client_with_exact_callbacks_and_pkce(self):
        calls = []

        def request(path, data=None, **kwargs):
            calls.append((path, data, kwargs))
            if data is None:
                return 200, [{"id": "client-id", "attributes": {"existing": "kept"}}], {}
            return 204, None, {}

        with patch.dict(os.environ, {"FRONTEND_PUBLIC_ORIGINS": "http://localhost:5173,http://127.0.0.1:5173"}), \
                patch.object(bootstrap, "request", side_effect=request):
            bootstrap.configure_frontend_client("test-token")
        client = calls[1][1]
        self.assertEqual(client["redirectUris"], ["http://localhost:5173/auth/callback", "http://127.0.0.1:5173/auth/callback"])
        self.assertEqual(client["webOrigins"], ["http://localhost:5173", "http://127.0.0.1:5173"])
        self.assertEqual(client["attributes"]["pkce.code.challenge.method"], "S256")
        self.assertEqual(client["attributes"]["existing"], "kept")
        self.assertEqual(calls[1][2]["method"], "PUT")

    def test_rejects_wildcard_and_insecure_remote_origins(self):
        for origin in ("*", "http://example.org", "https://example.org/path", "https://*.example.org"):
            with self.subTest(origin=origin), patch.dict(os.environ, {"FRONTEND_PUBLIC_ORIGINS": origin}):
                with self.assertRaises(RuntimeError):
                    bootstrap.frontend_origins()

    def test_imported_realm_matches_local_defaults(self):
        realm = json.loads((ROOT / "realm/civiclens-realm.json").read_text())
        client = next(c for c in realm["clients"] if c["clientId"] == "civiclens-frontend")
        with patch.dict(os.environ, {"FRONTEND_PUBLIC_ORIGINS": "http://localhost:5173,http://127.0.0.1:5173"}):
            origins = bootstrap.frontend_origins()
        self.assertEqual(client["redirectUris"], [o + "/auth/callback" for o in origins])
        self.assertEqual(client["webOrigins"], origins)
        self.assertEqual(client["attributes"]["pkce.code.challenge.method"], "S256")


if __name__ == "__main__":
    unittest.main()
