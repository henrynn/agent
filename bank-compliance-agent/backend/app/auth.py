from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _to_iso8601(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}")


def _hash_password(password: str, *, salt: str) -> str:
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return derived.hex()


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    username: str
    display_name: str
    roles: list[str]
    jurisdictions: list[str]
    region: str


class PasswordAuthService:
    def __init__(self) -> None:
        configured_secret = os.getenv("BANK_COMPLIANCE_SESSION_SECRET")
        self.cookie_name = os.getenv("BANK_COMPLIANCE_SESSION_COOKIE_NAME", "bc_session")
        self.cookie_secure = os.getenv("BANK_COMPLIANCE_SESSION_COOKIE_SECURE", "false").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        ttl_hours = max(int(os.getenv("BANK_COMPLIANCE_SESSION_TTL_HOURS", "8") or "8"), 1)
        self.session_ttl = timedelta(hours=ttl_hours)
        self._secret = configured_secret or secrets.token_urlsafe(48)
        self._users = self._load_users()
        if configured_secret is None:
            logger.warning(
                "BANK_COMPLIANCE_SESSION_SECRET is not set; generated an ephemeral session secret. Existing sessions will be invalidated on restart."
            )

    def _load_users(self) -> dict[str, dict[str, str | list[str]]]:
        configured_users = os.getenv("BANK_COMPLIANCE_AUTH_USERS_JSON")
        if configured_users:
            payload = json.loads(configured_users)
            if not isinstance(payload, list) or not payload:
                raise ValueError("BANK_COMPLIANCE_AUTH_USERS_JSON must be a non-empty JSON array.")

            users: dict[str, dict[str, str | list[str]]] = {}
            for item in payload:
                if not isinstance(item, dict):
                    raise ValueError("Each BANK_COMPLIANCE_AUTH_USERS_JSON entry must be a JSON object.")
                username = str(item["username"]).strip().lower()
                password = str(item["password"])
                salt = str(item.get("salt") or secrets.token_hex(16))
                users[username] = {
                    "user_id": str(item.get("user_id") or username),
                    "username": username,
                    "display_name": str(item.get("display_name") or username.replace(".", " ").title()),
                    "roles": [str(role).strip() for role in item.get("roles", ["compliance-analyst"]) if str(role).strip()],
                    "jurisdictions": [str(code).strip().upper() for code in item.get("jurisdictions", ["HK", "SG"]) if str(code).strip()],
                    "region": str(item.get("region") or "apac-north"),
                    "salt": salt,
                    "password_hash": _hash_password(password, salt=salt),
                }
            return users

        bootstrap_password = os.getenv("BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD")
        if bootstrap_password is None:
            bootstrap_password = secrets.token_urlsafe(12)
            logger.warning(
                "BANK_COMPLIANCE_BOOTSTRAP_ADMIN_PASSWORD is not set. Generated one-time bootstrap credentials: username=admin password=%s",
                bootstrap_password,
            )

        salt = secrets.token_hex(16)
        return {
            "admin": {
                "user_id": "admin",
                "username": "admin",
                "display_name": "Platform Administrator",
                "roles": [
                    "administrator",
                    "compliance-analyst",
                    "legal-reviewer",
                    "risk-manager",
                    "operations-user",
                ],
                "jurisdictions": ["HK", "SG", "CN", "JP", "AU"],
                "region": "apac-north",
                "salt": salt,
                "password_hash": _hash_password(bootstrap_password, salt=salt),
            }
        }

    def authenticate(self, username: str, password: str) -> AuthenticatedUser | None:
        normalized_username = username.strip().lower()
        if not normalized_username:
            return None
        record = self._users.get(normalized_username)
        if record is None:
            return None
        password_hash = _hash_password(password, salt=str(record["salt"]))
        if not hmac.compare_digest(password_hash, str(record["password_hash"])):
            return None
        return AuthenticatedUser(
            user_id=str(record["user_id"]),
            username=str(record["username"]),
            display_name=str(record["display_name"]),
            roles=[str(item) for item in record["roles"]],
            jurisdictions=[str(item) for item in record["jurisdictions"]],
            region=str(record["region"]),
        )

    def create_session_token(self, user: AuthenticatedUser) -> tuple[str, str]:
        expires_at = _utc_now() + self.session_ttl
        payload = {
            "sub": user.user_id,
            "username": user.username,
            "display_name": user.display_name,
            "roles": user.roles,
            "jurisdictions": user.jurisdictions,
            "region": user.region,
            "auth_mode": "password-session",
            "exp": int(expires_at.timestamp()),
        }
        payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        payload_segment = _b64url_encode(payload_bytes)
        signature = hmac.new(self._secret.encode("utf-8"), payload_segment.encode("ascii"), hashlib.sha256).digest()
        token = f"{payload_segment}.{_b64url_encode(signature)}"
        return token, _to_iso8601(expires_at)

    def read_session(self, token: str | None) -> dict[str, object] | None:
        if not token:
            return None
        try:
            payload_segment, signature_segment = token.split(".", 1)
            expected = hmac.new(self._secret.encode("utf-8"), payload_segment.encode("ascii"), hashlib.sha256).digest()
            if not hmac.compare_digest(_b64url_encode(expected), signature_segment):
                return None
            payload = json.loads(_b64url_decode(payload_segment))
        except (ValueError, json.JSONDecodeError, TypeError):
            return None
        expires_at = int(payload.get("exp", 0))
        if expires_at <= int(_utc_now().timestamp()):
            return None
        return payload
