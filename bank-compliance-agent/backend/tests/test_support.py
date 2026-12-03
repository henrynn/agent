from __future__ import annotations

import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.auth import AuthenticatedUser


TEST_ADMIN_PASSWORD = "TestAdmin123!"
TEST_SESSION_SECRET = "test-session-secret"


os.environ["BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD"] = TEST_ADMIN_PASSWORD
os.environ["BANK_COMPLIANCE_SESSION_SECRET"] = TEST_SESSION_SECRET
os.environ["BANK_COMPLIANCE_AF_CHECKPOINT_ROOT"] = str(Path(tempfile.gettempdir()) / "bankcompliance-af-checkpoints-tests")


def login_test_client(client: TestClient, *, username: str = "admin", password: str = TEST_ADMIN_PASSWORD) -> None:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    if response.status_code != 200:
        raise AssertionError(f"Expected test login to succeed, got {response.status_code}: {response.text}")


def set_client_session(
    client: TestClient,
    *,
    user_id: str,
    display_name: str,
    roles: list[str],
    jurisdictions: list[str],
    region: str = "apac-north",
) -> None:
    from backend.app.main import auth

    token, _ = auth.create_session_token(
        AuthenticatedUser(
            user_id=user_id,
            username=user_id,
            display_name=display_name,
            roles=roles,
            jurisdictions=jurisdictions,
            region=region,
        )
    )
    client.cookies.set(auth.cookie_name, token)