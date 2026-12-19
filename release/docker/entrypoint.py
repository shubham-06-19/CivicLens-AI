"""Local release initialization and OIDC provisioning. Never log secret values."""
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import sys
import tempfile

STATE = Path("/state")
ROLES = Path("/run/civiclens")
KEYS = ("DATABASE_PASSWORD", "KEYCLOAK_ADMIN_PASSWORD", "PROCESSOR_CLIENT_SECRET",
        "PROCESSOR_CALLBACK_SECRET", "NUTRITION_SUBMISSION_KEY",
        "SANITATION_SUBMISSION_KEY", "DEV_VIEWER_PASSWORD")


def validate_login():
    username = os.environ.get("DEV_ANALYST_USERNAME", "")
    password = os.environ.get("DEV_ANALYST_PASSWORD", "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,63}", username) or username == "civiclens-viewer":
        raise ValueError("Choose a distinct 3–64 character analyst username.")
    if len(password) < 12 or "\n" in password or "\r" in password:
        raise ValueError("Set DEV_ANALYST_PASSWORD to at least 12 characters.")
    return username, password


def atomic(path, content, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def initialize():
    username, password = validate_login()
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(STATE, 0o700)
    file = STATE / "credentials.json"
    if file.exists():
        state = json.loads(file.read_text())
        if state["analyst_username"] != username:
            raise ValueError("The existing installation uses a different analyst username. Restore it or use a new Compose project.")
        if any(not state.get(k) for k in KEYS):
            raise ValueError("Credential state is incomplete; restore the installation backup.")
    else:
        state = {k: secrets.token_hex(32) for k in KEYS}
        state["analyst_username"] = username
        atomic(file, json.dumps(state), 0o600)

    def envfile(name, values):
        atomic(ROLES / name, "".join(k + "=" + shlex.quote(v) + "\n" for k, v in values.items()), 0o444)

    envfile("database/env", {"POSTGRES_PASSWORD": state["DATABASE_PASSWORD"]})
    envfile("keycloak/env", {"KC_BOOTSTRAP_ADMIN_PASSWORD": state["KEYCLOAK_ADMIN_PASSWORD"]})
    backend = ("DATABASE_PASSWORD", "PROCESSOR_CLIENT_SECRET", "PROCESSOR_CALLBACK_SECRET",
               "NUTRITION_SUBMISSION_KEY", "SANITATION_SUBMISSION_KEY")
    processor = ("PROCESSOR_CLIENT_SECRET", "NUTRITION_SUBMISSION_KEY", "SANITATION_SUBMISSION_KEY")
    envfile("backend/env", {k: state[k] for k in backend})
    envfile("processor/env", {k: state[k] for k in processor})
    # A separate volume is mounted for this role only. The configured analyst
    # password is used on first creation or an explicit password reset.
    bootstrap = {k: state[k] for k in ("KEYCLOAK_ADMIN_PASSWORD", "PROCESSOR_CLIENT_SECRET", "DEV_VIEWER_PASSWORD")}
    bootstrap.update(DEV_ANALYST_USERNAME=username, DEV_ANALYST_PASSWORD=password,
                     DEV_VIEWER_USERNAME="civiclens-viewer", KEYCLOAK_ADMIN_USERNAME="admin")
    atomic(ROLES / "bootstrap/config.json", json.dumps(bootstrap), 0o400)
    atomic(ROLES / "realm/civiclens-realm.json", Path("/release/civiclens-realm.json").read_text(), 0o444)
    print("Release credentials initialized or preserved.")


def provision(reset=False):
    import keycloak_bootstrap as kc
    values = json.loads((ROLES / "bootstrap/config.json").read_text())
    os.environ.update(values)
    original = kc.create_user
    def create_if_missing(token, username, password, role):
        from urllib.parse import quote
        status, users, _ = kc.request("/admin/realms/civiclens/users?username=" + quote(username) + "&exact=true", token=token)
        if status != 200:
            raise RuntimeError("User lookup failed")
        if not users:
            original(token, username, password, role)
    if reset:
        original(kc.admin_token(), values["DEV_ANALYST_USERNAME"], values["DEV_ANALYST_PASSWORD"], "analyst")
        print("Analyst password reset completed.")
    else:
        kc.create_user = create_if_missing
        kc.main()


if __name__ == "__main__":
    try:
        action = sys.argv[1]
        if action == "init":
            initialize()
        elif action == "oidc":
            provision()
        elif action == "reset-analyst-password":
            provision(reset=True)
        else:
            raise ValueError("Unknown release action")
    except Exception as exc:
        # Avoid exception bodies from authentication responses.
        print("Release initialization failed (" + type(exc).__name__ + ").", file=sys.stderr)
        sys.exit(1)
