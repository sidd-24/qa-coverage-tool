"""
User authentication as described in features/sample_feature.md.
A small in-memory service: this is the code the regression suite tests.
"""
import hashlib
import hmac
import secrets
import time

MIN_PASSWORD_LENGTH = 8
SESSION_TTL_SECONDS = 24 * 60 * 60


def _response(status: int, data: dict | None = None, error: str | None = None) -> dict:
    return {"status": status, "data": data, "error": error}


def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 100_000)


class AuthService:
    def __init__(self, clock=time.time):
        # clock is injectable so tests can jump 24 hours ahead without waiting
        self._clock = clock
        self._users = {}     # email -> (salt, password hash)
        self._sessions = {}  # token -> (email, expires_at)

    def register(self, email: str, password: str) -> dict:
        email = email.strip().lower()
        if "@" not in email:
            return _response(400, error="Invalid email")
        if len(password) < MIN_PASSWORD_LENGTH:
            return _response(400, error=f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
        if email in self._users:
            return _response(409, error="Email already exists")

        salt = secrets.token_bytes(16)
        self._users[email] = (salt, _hash_password(password, salt))
        return _response(201, data={"email": email})

    def login(self, email: str, password: str) -> dict:
        email = email.strip().lower()
        # same answer and same hashing work for an unknown email and a wrong password,
        # so neither the reply nor its timing shows which emails exist
        salt, stored_hash = self._users.get(email, (b"", b""))
        if not hmac.compare_digest(stored_hash, _hash_password(password, salt)):
            return _response(401, error="Invalid credentials")

        token = secrets.token_urlsafe(32)
        expires_at = self._clock() + SESSION_TTL_SECONDS
        self._sessions[token] = (email, expires_at)
        return _response(200, data={"token": token, "expires_at": expires_at})

    def current_user(self, token: str) -> dict:
        session = self._sessions.get(token)
        if session is None or self._clock() >= session[1]:
            self._sessions.pop(token, None)
            return _response(401, error="Invalid or expired token")
        return _response(200, data={"email": session[0]})

    def logout(self, token: str) -> dict:
        session = self.current_user(token)
        if session["error"]:
            return session
        del self._sessions[token]
        return _response(200, data={})
