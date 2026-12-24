"""
Tests for the scripts/generate_tests.py CLI.
A fake Groq client stands in for the real one: no network, no API key.
"""
from types import SimpleNamespace

import pytest

from scripts import generate_tests

FAKE_REPLY = "```python\ndef test_generated():\n    assert True\n```"


def fake_groq(calls, finish_reason="stop"):
    """A stand-in for Groq that records each request and returns FAKE_REPLY."""
    def create(**kwargs):
        calls.append(kwargs)
        choice = SimpleNamespace(message=SimpleNamespace(content=FAKE_REPLY), finish_reason=finish_reason)
        return SimpleNamespace(choices=[choice])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return lambda api_key: client


@pytest.fixture
def llm_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(generate_tests, "Groq", fake_groq(calls))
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


def test_cut_off_reply_is_not_saved(llm_calls, feature_file, tmp_path, monkeypatch):
    monkeypatch.setattr(generate_tests, "Groq", fake_groq(llm_calls, finish_reason="length"))
    out = tmp_path / "test_feature.py"

    with pytest.raises(SystemExit, match="cut off"):
        generate_tests.main([str(feature_file), "--out", str(out)])

    assert not out.exists()


def test_feature_file_is_read_as_utf8(llm_calls, tmp_path):
    feature = tmp_path / "feature.md"
    feature.write_text("- Größe prüfen", encoding="utf-8")
    generate_tests.main([str(feature), "--out", str(tmp_path / "test_feature.py")])

    assert "- Größe prüfen" in llm_calls[0]["messages"][0]["content"]


@pytest.mark.parametrize("reply, expected", [
    ("```python\nx = 1\n```", "x = 1\n"),
    ("Here you go:\n```\nx = 1\n```\nDone.", "x = 1\n"),
    ("```ts\na()\n```\n```ts\nb()\n```", "a()\n\n\nb()\n"),
    ("x = 1", "x = 1\n"),
])
def test_strip_code_fences(reply, expected):
    assert generate_tests.strip_code_fences(reply) == expected
