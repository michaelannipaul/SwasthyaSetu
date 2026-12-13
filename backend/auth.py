"""Small signed-token authentication for the two demo-only patient accounts."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

DEMO_ACCOUNTS = {
    "rahul_das": {
        "password_hash": hashlib.sha256(b"demo123").hexdigest(),
        "display_name": "Rahul Das",
    },
    "anita_roy": {
        "password_hash": hashlib.sha256(b"demo123").hexdigest(),
        "display_name": "Anita Roy",
    },
}

# A process-local fallback keeps local demos runnable. Set APP_SECRET_KEY to a
# persistent, random secret for deployments; never use the demo accounts live.
_SIGNING_KEY = os.getenv("APP_SECRET_KEY", "").encode("utf-8") or secrets.token_bytes(32)
_bearer = HTTPBearer(auto_error=False)
TOKEN_TTL_SECONDS = 60 * 60 * 12


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_token(user_id: str) -> str:
    payload = json.dumps(
        {"sub": user_id, "exp": int(time.time()) + TOKEN_TTL_SECONDS},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded = _b64encode(payload)
    signature = hmac.new(_SIGNING_KEY, encoded.encode("ascii"), hashlib.sha256).digest()
    return "{}.{}".format(encoded, _b64encode(signature))


def verify_token(token: str) -> Optional[str]:
    try:
        encoded, supplied_signature = token.split(".", 1)
        expected = hmac.new(_SIGNING_KEY, encoded.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64decode(supplied_signature)):
            return None
        payload = json.loads(_b64decode(encoded).decode("utf-8"))
        user_id = payload.get("sub")
        if payload.get("exp", 0) <= int(time.time()) or user_id not in DEMO_ACCOUNTS:
            return None
        return user_id
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def authenticate(username: str, password: str) -> Optional[Dict[str, str]]:
    account = DEMO_ACCOUNTS.get(username)
    if not account:
        return None
    candidate_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(account["password_hash"], candidate_hash):
        return None
    return {"user_id": username, "display_name": account["display_name"]}


def current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> Dict[str, str]:
    user_id = verify_token(credentials.credentials) if credentials else None
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in again to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"user_id": user_id, "display_name": DEMO_ACCOUNTS[user_id]["display_name"]}
