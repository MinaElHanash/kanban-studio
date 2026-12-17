import hashlib
import hmac
import os
import secrets

SESSION_COOKIE_NAME = "pm_session"
PBKDF2_ITERATIONS = 200_000


def _session_secret() -> bytes:
    return os.environ.get("SESSION_SECRET", "pm-mvp-local-session-secret").encode("utf-8")


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    _, iterations_str, salt, expected_digest = parts
    try:
        iterations = int(iterations_str)
        salt_bytes = bytes.fromhex(salt)
    except ValueError:
        return False
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        iterations,
    ).hex()
    return hmac.compare_digest(actual_digest, expected_digest)


def create_session_token(user_id: int, username: str) -> str:
    payload = f"{user_id}:{username}"
    sig = hmac.new(_session_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def parse_session_token(token: str) -> tuple[int, str] | None:
    parts = token.split(":")
    if len(parts) != 3:
        return None
    user_id_str, username, provided_sig = parts
    payload = f"{user_id_str}:{username}"
    expected_sig = hmac.new(
        _session_secret(), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None
    try:
        return int(user_id_str), username
    except ValueError:
        return None
