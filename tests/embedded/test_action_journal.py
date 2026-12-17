import json
from datetime import UTC, datetime

from agritech.embedded.action_journal import JsonlActionJournal
from agritech.embedded.approval import JournalEntry


def entry(event: str, **overrides) -> JournalEntry:
    fields = {
        "at": datetime(2026, 12, 15, 10, 0, 5, tzinfo=UTC),
        "event": event,
        "proposal_id": "abc123",
        "action": "takeoff",
        "parameters": {"altitude_m": 2.0},
        "proposed_by": "agent",
    }
    return JournalEntry(**{**fields, **overrides})


def test_each_entry_is_one_json_line_with_the_fields_of_the_trial_log(tmp_path):
    journal = JsonlActionJournal(tmp_path / "approvals.jsonl")

    journal.record(entry("approved", approver="Mamadou"))

    [line] = (tmp_path / "approvals.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(line) == {
        "action": "takeoff",
        "approver": "Mamadou",
        "at": "2026-12-15T10:00:05+00:00",
        "detail": "",
        "event": "approved",
        "parameters": {"altitude_m": 2.0},
        "proposal_id": "abc123",
        "proposed_by": "agent",
        "result": None,
    }


def test_entries_are_appended_never_overwritten(tmp_path):
    path = tmp_path / "approvals.jsonl"
    JsonlActionJournal(path).record(entry("proposed"))
    JsonlActionJournal(path).record(entry("approved", approver="Mamadou"))

    events = [json.loads(line)["event"] for line in path.read_text().splitlines()]

    assert events == ["proposed", "approved"]


def test_the_journal_creates_its_folder(tmp_path):
    path = tmp_path / "logs" / "trial" / "approvals.jsonl"

    JsonlActionJournal(path).record(entry("proposed"))

    assert path.exists()


def test_a_result_that_is_not_json_is_kept_as_text(tmp_path):
    path = tmp_path / "approvals.jsonl"

    JsonlActionJournal(path).record(entry("executed", result={"when": object}))

    assert "when" in json.loads(path.read_text())["result"]
