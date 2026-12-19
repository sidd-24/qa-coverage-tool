"""
Tests for the scripts/generate_tests.py CLI.
A fake Groq client stands in for the real one: no network, no API key.
"""
from types import SimpleNamespace

import pytest

from scripts import generate_tests

FAKE_REPLY = "```python\ndef test_generated():\n    assert True\n```"


@pytest.fixture
def llm_calls(monkeypatch):
    """Replace Groq with a fake that records each request and returns FAKE_REPLY."""
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        message = SimpleNamespace(content=FAKE_REPLY)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(generate_tests, "Groq", lambda api_key: fake_client)
    monkeypatch.setattr(generate_tests, "load_dotenv", lambda: None)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    return calls


@pytest.fixture
def feature_file(tmp_path):
    path = tmp_path / "feature.md"
    path.write_text("# Feature: Login\n- User gets 401 on invalid credentials\n")
    return path


def test_cli_writes_generated_tests_without_fences(llm_calls, feature_file, tmp_path):
    out = tmp_path / "generated" / "test_feature.py"
    generate_tests.main([str(feature_file), "--framework", "pytest", "--out", str(out)])

    assert out.read_text() == "def test_generated():\n    assert True\n"
    prompt = llm_calls[0]["messages"][0]["content"]
    assert "User gets 401 on invalid credentials" in prompt
    assert "Generate test cases in python" in prompt


def test_cli_asks_for_typescript_with_jest(llm_calls, feature_file, tmp_path):
    out = tmp_path / "feature.test.ts"
    generate_tests.main([str(feature_file), "--framework", "jest", "--out", str(out)])

    assert "Generate test cases in typescript" in llm_calls[0]["messages"][0]["content"]


def test_cli_refuses_to_overwrite_existing_file(llm_calls, feature_file, tmp_path):
    out = tmp_path / "test_feature.py"
    out.write_text("# reviewed by a human\n")

    with pytest.raises(SystemExit):
        generate_tests.main([str(feature_file), "--out", str(out)])

    assert out.read_text() == "# reviewed by a human\n"
    assert llm_calls == []


@pytest.mark.parametrize("reply, expected", [
    ("```python\nx = 1\n```", "x = 1\n"),
    ("Here you go:\n```\nx = 1\n```\nDone.", "x = 1\n"),
    ("```ts\na()\n```\n```ts\nb()\n```", "a()\n\n\nb()\n"),
    ("x = 1", "x = 1\n"),
])
def test_strip_code_fences(reply, expected):
    assert generate_tests.strip_code_fences(reply) == expected
