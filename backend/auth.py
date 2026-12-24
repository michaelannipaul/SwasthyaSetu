"""Signed bearer tokens backed by persisted user accounts."""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import db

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
        if payload.get("exp", 0) <= int(time.time()) or not isinstance(user_id, str):
            return None
        return user_id
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def normalize_phone_number(phone: str) -> str:
    normalized = re.sub(r"[\s-]", "", phone.strip())
    if normalized.startswith("+"):
        normalized = normalized[1:]
    if not re.fullmatch(r"[0-9]+", normalized):
        raise ValueError("Enter a valid 10-digit phone number.")
    if len(normalized) == 12 and normalized.startswith("91"):
        normalized = normalized[2:]
    if len(normalized) != 10:
        raise ValueError("Enter a valid 10-digit phone number.")
    return normalized


def normalize_abha_id(abha_id: str) -> str:
    """Normalize and validate a 14-digit ABHA (Ayushman Bharat Health Account) ID."""
    normalized = re.sub(r"[\s-]", "", abha_id.strip())
    if not re.fullmatch(r"[0-9]{14}", normalized):
        raise ValueError("Enter a valid 14-digit ABHA ID.")
    return normalized


def authenticate(phone: str, password: str) -> Optional[Dict[str, Any]]:
    try:
        normalized_phone = normalize_phone_number(phone)
    except ValueError:
        return None
    account = db.get_user_by_phone(normalized_phone)
    if not account or not verify_password(password, account["password_hash"]):
        return None
    return {
        "user_id": account["username"],
        "display_name": account["full_name"],
        "role": account["role"],
        "phone": account["phone"],
        "abha_id": account.get("abha_id"),
        "hospital": account.get("hospital"),
        "department": account.get("department"),
        "geniffy_space_id": account["geniffy_space_id"],
    }


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64
    )
    return "scrypt${}${}".format(
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        algorithm, salt_text, digest_text = encoded_hash.split("$", 2)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=len(expected)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> Dict[str, Any]:
    user_id = verify_token(credentials.credentials) if credentials else None
    account = db.get_user(user_id) if user_id else None
    if not account:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in again to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {
        "user_id": account["username"],
        "display_name": account["full_name"],
        "role": account["role"],
        "phone": account["phone"],
        "abha_id": account.get("abha_id"),
        "hospital": account.get("hospital"),
        "department": account.get("department"),
        "geniffy_space_id": account["geniffy_space_id"],
    }
