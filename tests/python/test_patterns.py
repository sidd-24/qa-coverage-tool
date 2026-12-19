"""
Reusable test patterns for common scenarios.
Import these into specific test files.
"""

def assert_valid_token(token: str):
    """Pattern: validate a token looks correct."""
    assert token is not None
    assert len(token) > 10
    assert isinstance(token, str)

def assert_error_response(response: dict, expected_status: int):
    """Pattern: validate an error response shape."""
    assert response["status"] == expected_status
    assert response["error"] is not None
    assert response["data"] is None

def assert_success_response(response: dict, expected_status: int = 200):
    """Pattern: validate a success response shape."""
    assert response["status"] == expected_status
    assert response["data"] is not None
    assert response["error"] is None
