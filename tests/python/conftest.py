import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import pytest

from app.auth import AuthService


class FakeClock:
    """Stands in for time.time so session expiry can be tested instantly."""

    def __init__(self, now: float = 1_700_000_000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def mock_user():
    return {"email": "test@example.com", "password": "securepass123"}

@pytest.fixture
def clock():
    return FakeClock()

@pytest.fixture
def auth(clock):
    return AuthService(clock=clock)

@pytest.fixture
def registered_user(auth, mock_user):
    auth.register(mock_user["email"], mock_user["password"])
    return mock_user

@pytest.fixture
def auth_token(auth, registered_user):
    return auth.login(registered_user["email"], registered_user["password"])["data"]["token"]
