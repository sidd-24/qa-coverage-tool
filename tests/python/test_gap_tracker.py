"""Tests for the scripts/coverage_gap_tracker.py CLI, run on a temporary gap file."""
import json

import pytest

from scripts import coverage_gap_tracker as tracker


@pytest.fixture
def gaps_file(tmp_path, monkeypatch):
    # GAP-002 was deleted by hand, so there are fewer gaps than the highest number
    gap = {"feature": "Login", "area": "Passwort prüfen", "status": "open", "priority": "high", "notes": ""}
    path = tmp_path / "gaps.json"
    path.write_text(json.dumps({"gaps": [{"id": "GAP-001", **gap}, {"id": "GAP-003", **gap}]},
                               ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(tracker, "GAPS_FILE", str(path))
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))["gaps"]


def test_close_changes_only_that_gap(gaps_file):
    tracker.main(["close", "GAP-003"])
    assert [g["status"] for g in read(gaps_file)] == ["open", "closed"]
    assert "Passwort prüfen" in gaps_file.read_text(encoding="utf-8")   # umlauts survive a save


def test_closing_an_unknown_gap_fails(gaps_file):
    with pytest.raises(SystemExit, match="GAP-999"):
        tracker.main(["close", "GAP-999"])


def test_new_gap_never_repeats_an_id(gaps_file):
    tracker.main(["add", "Payments", "Refund flow", "high", "Not yet automated"])
    assert [g["id"] for g in read(gaps_file)] == ["GAP-001", "GAP-003", "GAP-004"]


def test_open_hides_closed_gaps(gaps_file, capsys):
    tracker.main(["close", "GAP-001"])
    tracker.main(["open"])
    shown = capsys.readouterr().out
    assert "(1 found)" in shown and "[GAP-003]" in shown and "[GAP-001]" not in shown


@pytest.mark.parametrize("arguments", [["add", "Payments"], ["add", "Payments", "Refund flow", "urgent", ""], ["clsoe"]])
def test_wrong_arguments_fail(gaps_file, arguments):
    before = gaps_file.read_bytes()
    with pytest.raises(SystemExit) as error:
        tracker.main(arguments)
    assert error.value.code == 2 and gaps_file.read_bytes() == before
