"""
Regression tests — baseline coverage that must always pass.
Written by hand: one or more tests per acceptance criterion in
features/sample_feature.md, run against app/auth.py.
"""
from app import auth as auth_module
from app.auth import SESSION_TTL_SECONDS

from test_patterns import (
    assert_valid_token, assert_error_response, assert_success_response
)


class TestAuthRegistration:
    """Regression: User registration behavior."""

    def test_register_with_email_and_password(self, auth, mock_user):
        response = auth.register(mock_user["email"], mock_user["password"])
        assert_success_response(response, 201)
        assert response["data"]["email"] == mock_user["email"]

    def test_password_under_8_chars_rejected(self, auth):
        assert_error_response(auth.register("short@example.com", "abc1234"), 400)

    def test_password_of_exactly_8_chars_accepted(self, auth):
        assert_success_response(auth.register("edge@example.com", "abcd1234"), 201)

    def test_password_length_counts_an_emoji_as_one_character(self, auth):
        assert_error_response(auth.register("emoji@example.com", "\U0001F600" * 7), 400)

    def test_duplicate_email_rejected(self, auth, registered_user):
        # emails are compared case-insensitively
        response = auth.register(registered_user["email"].upper(), "anotherpass1")
        assert_error_response(response, 409)

    def test_invalid_email_rejected(self, auth):
        assert_error_response(auth.register("not-an-email", "securepass123"), 400)


class TestAuthLogin:
    """Regression: Login behavior."""

    def test_login_with_valid_credentials(self, auth, registered_user):
        response = auth.login(registered_user["email"], registered_user["password"])
        assert_success_response(response)
        assert_valid_token(response["data"]["token"])

    def test_wrong_password_returns_401(self, auth, registered_user):
        assert_error_response(auth.login(registered_user["email"], "wrongpass123"), 401)

    def test_unknown_email_returns_401(self, auth):
        assert_error_response(auth.login("nobody@example.com", "securepass123"), 401)

    def test_unknown_email_costs_the_same_hashing_work(self, auth, monkeypatch):
        # without it, a fast reply would reveal that the email is not registered
        calls = []
        real_hash = auth_module._hash_password
        monkeypatch.setattr(auth_module, "_hash_password", lambda *args: calls.append(args) or real_hash(*args))
        auth.login("nobody@example.com", "securepass123")
        assert len(calls) == 1


class TestAuthSessions:
    """Regression: Session token lifetime and logout."""

    def test_token_identifies_user(self, auth, auth_token, registered_user):
        response = auth.current_user(auth_token)
        assert_success_response(response)
        assert response["data"]["email"] == registered_user["email"]

    def test_token_still_valid_just_before_24_hours(self, auth, auth_token, clock):
        clock.now += SESSION_TTL_SECONDS - 1
        assert_success_response(auth.current_user(auth_token))

    def test_token_expires_after_24_hours(self, auth, auth_token, clock):
        clock.now += SESSION_TTL_SECONDS
        assert_error_response(auth.current_user(auth_token), 401)

    def test_unknown_token_rejected(self, auth):
        assert_error_response(auth.current_user("not-a-real-token"), 401)

    def test_logout_invalidates_token(self, auth, auth_token):
        assert_success_response(auth.logout(auth_token))
        assert_error_response(auth.current_user(auth_token), 401)

    def test_logout_with_unknown_token_returns_401(self, auth):
        assert_error_response(auth.logout("not-a-real-token"), 401)

    def test_logout_with_expired_token_returns_401(self, auth, auth_token, clock):
        clock.now += SESSION_TTL_SECONDS
        assert_error_response(auth.logout(auth_token), 401)
