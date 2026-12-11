"""The 2023 test year is scored once: a second run is refused unless a reason is given, and every attempt is
logged in the committed record (A, 2026-12-11)."""
import json

import pytest

from outage.models.predict import check_not_scored, write_record

PARAMS = {"artifacts": {"features_version": 2}, "decision": {"alert_budget_per_day": 10}, "seed": 42}


def test_first_scoring_is_allowed_and_recorded(tmp_path):
    record = tmp_path / "test_scoring_record.json"
    assert check_not_scored(record, None) is None
    f = tmp_path / "predictions_logreg_v2_test.parquet"
    f.write_bytes(b"x")
    write_record(record, PARAMS, [f], None)
    rec = json.loads(record.read_text())
    assert rec["first_scoring"]["alert_budget_per_day"] == 10
    assert "predictions_logreg_v2_test.parquet" in rec["first_scoring"]["files"]
    assert rec["rerun_attempts"] == []


def test_rerun_without_reason_is_refused_and_logged(tmp_path):
    record = tmp_path / "test_scoring_record.json"
    write_record(record, PARAMS, [], None)
    with pytest.raises(SystemExit, match="FLAG"):
        check_not_scored(record, None)
    attempts = json.loads(record.read_text())["rerun_attempts"]
    assert len(attempts) == 1 and attempts[0]["allowed"] is False


def test_rerun_with_reason_is_allowed_and_logged(tmp_path):
    record = tmp_path / "test_scoring_record.json"
    write_record(record, PARAMS, [], None)
    rec = check_not_scored(record, "scoring bug in score_frame")
    write_record(record, PARAMS, [], rec)
    attempt = json.loads(record.read_text())["rerun_attempts"][0]
    assert attempt["allowed"] is True and attempt["reason"] == "scoring bug in score_frame"
    assert "completed" in attempt
