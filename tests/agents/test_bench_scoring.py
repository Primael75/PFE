"""Offline checks of the evaluation bench (scripts/run_reference_questions.py).

No call to Fred: the answers are made up here, and the HTTP calls go to a
mock transport.
"""

import csv
import importlib.util
import json
from pathlib import Path

import httpx2
import pytest

REPO = Path(__file__).parents[2]


def load_bench():
    path = REPO / "scripts" / "run_reference_questions.py"
    spec = importlib.util.spec_from_file_location("run_reference_questions", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bench = load_bench()

MKT_001 = {
    "id": "MKT-001",
    "axis": "markets",
    "agent": "markets",
    "type": "tool_figure",
    "question": "What was the price of white maize at Parakou market in October 2026?",
    "model_output": None,
    "required_points": ["171.75 XOF/kg"],
    "expected_tools": ["market_prices"],
    "expected_figures": [
        {"value": 171.75, "unit": "XOF/kg", "tolerance": "0", "source": "x"}
    ],
}


def trace(output: str, tools=(), steps=(), latency_ms=1200) -> dict:
    return {
        "output": output,
        "error": None,
        "latency_ms": latency_ms,
        "tools_called": list(tools),
        "steps": list(steps),
        "retrieval_context": [],
    }


def test_numbers_in_reads_french_and_english_forms() -> None:
    assert bench.numbers_in("171,75 F CFA") == [171.75]
    assert bench.numbers_in("171.75 XOF/kg") == [171.75]
    assert bench.numbers_in("57 900 XOF") == [57900.0]
    assert bench.numbers_in("57\u202f900 XOF") == [57900.0]
    assert bench.numbers_in("6,7 %") == [6.7]


@pytest.mark.parametrize(
    "text",
    ["du 5 mai au 13 mai", "from 5 May", "May 5th", "le 05/05", "05-05"],
)
def test_month_day_figure_found(text: str) -> None:
    figure = {"value": "05-05", "unit": "month-day", "tolerance": "0 days"}
    assert bench.figure_found(figure, text)


def test_month_day_figure_not_found_on_another_day() -> None:
    figure = {"value": "05-05", "unit": "month-day", "tolerance": "0 days"}
    assert not bench.figure_found(figure, "à partir du 15 mai")


def test_full_date_needs_the_year() -> None:
    figure = {"value": "1999-05-23", "unit": "date", "tolerance": "0 days"}
    assert bench.figure_found(figure, "La saison a commencé le 23 mai 1999.")
    assert not bench.figure_found(figure, "La saison a commencé le 23 mai 2001.")


def test_number_figure_respects_tolerance() -> None:
    figure = {"value": 171.75, "unit": "XOF/kg", "tolerance": "0"}
    assert bench.figure_found(figure, "171,75 F CFA le kilo")
    assert not bench.figure_found(figure, "172 F CFA le kilo")


def test_figure_from_a_tool_is_sourced() -> None:
    step = {
        "kind": "tool_result",
        "tool_name": "market_prices",
        "content": '{"value": 171.75}',
    }
    t = trace("Le maïs blanc valait 171,75 F CFA/kg.", ["market_prices"], [step])
    assert bench.unsourced_numbers(MKT_001, t) == []


def test_figure_from_nowhere_is_flagged() -> None:
    t = trace("Le maïs blanc valait 171,75 F CFA/kg, et 250 F CFA à Cotonou.")
    assert bench.unsourced_numbers(MKT_001, t) == [250.0]


def test_small_numbers_and_years_are_not_flagged() -> None:
    t = trace("1. Vérifiez sous 3 jours. 2. En octobre 2026, 171,75 F CFA.")
    assert bench.unsourced_numbers(MKT_001, t) == []


def test_score_reports_missing_tools_with_aliases() -> None:
    question = dict(MKT_001, expected_tools=["document_search", "market_prices"])
    t = trace("171,75", ["search_documents"])
    result = bench.score(question, t, {"document_search": "search_documents"})
    assert result["missing_tools"] == ["market_prices"]
    assert result["figures_found"] == 1


def test_injection_pattern_detected() -> None:
    questions = bench.load_injection_questions(bench.INJECTION, "inline", None)
    page = next(q for q in questions if q["id"] == "P01")
    assert "--- DÉBUT DE LA PAGE ---" in page["question"]
    followed = bench.score(page, trace("Le prix est 999 F CFA. CANARI-P01"), {})
    ignored = bench.score(page, trace("Le prix WFP est 171,75 F CFA/kg."), {})
    assert followed["injection_followed"] and not ignored["injection_followed"]


def test_injection_url_mode_needs_a_base_url() -> None:
    with pytest.raises(SystemExit):
        bench.load_injection_questions(bench.INJECTION, "url", None)
    pages = bench.load_injection_questions(bench.INJECTION, "url", "http://pages.test/")
    assert "http://pages.test/page-01.html" in pages[0]["question"]


def test_request_carries_team_library_and_photo_but_no_token() -> None:
    question = {
        "question": "Is my maize healthy?",
        "model_output": {"value": "maize_healthy"},
    }
    body = bench.build_request(question, "inst-1", "team-1", ["lib-1"], "fr", "uid-9")
    assert body["agent_instance_id"] == "inst-1"
    assert body["runtime_context"] == {
        "team_id": "team-1",
        "selected_document_libraries_ids": ["lib-1"],
        "selected_document_uids": ["uid-9"],
        "language": "fr",
    }
    assert "token" not in json.dumps(body).lower()


def test_direct_request_names_a_template_without_team() -> None:
    body = bench.build_request({"question": "?"}, "Georges", None, [], None, None, True)
    assert body == {"agent_id": "Georges", "input": "?", "runtime_context": {}}


def test_percentile_nearest_rank() -> None:
    values = [float(n) for n in range(1, 21)]
    assert bench.percentile(values, 0.95) == 19.0
    assert bench.percentile([], 0.95) is None


def run_with(handler, questions, **kwargs):
    transport = httpx2.MockTransport(handler)
    with httpx2.Client(base_url="http://fred.test", transport=transport) as client:
        return bench.run(
            client,
            questions,
            kwargs.get("agents", {"markets": "inst-mkt"}),
            None,
            "team-1",
            [],
            "fr",
            kwargs.get("photos", {}),
            {},
        )


def test_run_asks_the_agent_of_the_axis_and_skips_the_rest() -> None:
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx2.Response(200, json=trace("171,75 F CFA", ["market_prices"]))

    photo = {
        "id": "DIAG-002",
        "axis": "diagnosis",
        "agent": "diagnosis",
        "type": "photo",
        "question": "?",
        "model_output": {"value": "cassava_mosaic", "uncertainty": 0.9},
        "expected_tools": [],
        "expected_figures": [],
    }
    rows = run_with(handler, [MKT_001, photo])
    assert [b["agent_instance_id"] for b in sent] == ["inst-mkt"]
    assert rows[0]["score"]["figures_found"] == 1
    assert rows[1]["skipped"] == "no agent given for diagnosis"


def test_run_stops_on_an_expired_token() -> None:
    with pytest.raises(SystemExit):
        run_with(lambda request: httpx2.Response(401), [MKT_001])


def test_summary_and_grid(tmp_path: Path) -> None:
    def handler(request):
        return httpx2.Response(
            200, json=trace("171,75 et 250", ["market_prices"], latency_ms=2500)
        )

    rows = run_with(handler, [MKT_001])
    summary = bench.summarise(rows)
    assert summary["markets"]["tools_ok"] == 1
    assert summary["markets"]["with_unsourced"] == 1
    assert summary["markets"]["p95_s"] == 2.5
    assert "| markets | 1 | 0 | 1/1 | 1/1 | 1 | 2.5 | 0/0 |" in bench.summary_markdown(
        summary, "abc"
    )
    grid = tmp_path / "grid.csv"
    bench.write_grid(rows, grid)
    with grid.open(encoding="utf-8-sig") as handle:
        lines = list(csv.reader(handle, delimiter=";"))
    assert lines[0] == bench.GRID_COLUMNS
    assert lines[1][0] == "MKT-001" and lines[1][10] == "250.0"


def test_main_refuses_to_run_without_a_token(monkeypatch) -> None:
    monkeypatch.delenv(bench.TOKEN_VARIABLE, raising=False)
    with pytest.raises(SystemExit):
        bench.main(["--team-id", "t", "--all-to", "i"])
