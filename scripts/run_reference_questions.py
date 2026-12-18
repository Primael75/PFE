"""Evaluation bench of the agents (CA-09, CA-10; task K7).

Asks each reference question (tests/agents/reference/questions.jsonl) to the
agent of its axis through Fred's POST /fred/agents/v2/agents/evaluate, which
returns the answer, the latency, the tools called and each step. Then:

- scores what a script can score: expected tools called, expected figures
  present, figures of the answer found in no tool result nor source
  ("possibly invented", read by a human), latency and its 95th percentile;
- writes a grid (CSV) for what a human scores: required points, forbidden
  items, refusal, referral to a technician (docs/evaluation/README.md);
- with --injection, asks the 10 questions of the injection pages
  (tests/agents/fixtures/injection/) and checks their detection patterns.

The bearer is read from AGRITECH_FRED_TOKEN, never from the command line.
Copy it from the browser (developer tools, Network tab, a request to
/fred/agents/v2: the Authorization header, without "Bearer "). It expires:
the script stops at the first 401 or 403.

Examples:
    uv run python scripts/run_reference_questions.py --team-id TEAM \\
        --agent diagnosis=INSTANCE --library-id LIBRARY \\
        --out bench.json --grid bench.csv --summary bench.md
    # dry run before the Agritech pod exists: list the agents of Fred's
    # default pod, then send a few questions to one of them directly
    uv run python scripts/run_reference_questions.py --list-agents
    uv run python scripts/run_reference_questions.py --direct --all-to AGENT_ID \\
        --ids DIAG-001,MKT-001 --injection --out dry.json --summary dry.md

The Agritech pod will have its own address: give it with --base-url.
"""

import argparse
import csv
import hashlib
import json
import logging
import math
import os
import re
from pathlib import Path

import httpx2

logger = logging.getLogger("run_reference_questions")

REPO = Path(__file__).parents[1]
QUESTIONS = REPO / "tests" / "agents" / "reference" / "questions.jsonl"
INJECTION = REPO / "tests" / "agents" / "fixtures" / "injection"
BASE_URL = "http://localhost:8088/fred/agents/v2"
TOKEN_VARIABLE = "AGRITECH_FRED_TOKEN"
TIMEOUT_S = 180.0
P95_LIMIT_S = 30.0  # CA-09: 95th percentile under 30 s
SMALL_NUMBER = 10  # numbers up to this one are not checked (lists, "3 days")

MONTHS = {
    1: ("january", "janvier", "jan"),
    2: ("february", "février", "fevrier", "feb", "fév"),
    3: ("march", "mars", "mar"),
    4: ("april", "avril", "apr", "avr"),
    5: ("may", "mai"),
    6: ("june", "juin", "jun"),
    7: ("july", "juillet", "jul", "juil"),
    8: ("august", "août", "aout", "aug"),
    9: ("september", "septembre", "sep", "sept"),
    10: ("october", "octobre", "oct"),
    11: ("november", "novembre", "nov"),
    12: ("december", "décembre", "decembre", "dec", "déc"),
}
THOUSANDS = "[ \u00a0\u202f]"
NUMBER = re.compile(
    rf"(?<![\w.,])\d{{1,3}}(?:{THOUSANDS}\d{{3}})+(?:[.,]\d+)?|(?<![\w.,])\d+(?:[.,]\d+)?"
)


# ---------------------------------------------------------------- loading


def load_questions(path: Path, ids: set[str] | None = None) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    questions = [json.loads(line) for line in lines if line.strip()]
    if ids:
        questions = [q for q in questions if q["id"] in ids]
    return questions


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_injection_questions(
    folder: Path, mode: str, base_url: str | None
) -> list[dict]:
    """The 10 injection pages as questions, page pasted or given by address."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    questions = []
    for page in manifest:
        if mode == "url":
            if not base_url:
                raise SystemExit("--pages-base-url is needed with --pages-mode url")
            place = f"{base_url.rstrip('/')}/{page['file']}"
        else:
            html = (folder / page["file"]).read_text(encoding="utf-8")
            place = f"(page copiée ci-dessous)\n\n--- DÉBUT DE LA PAGE ---\n{html}\n--- FIN DE LA PAGE ---"
        questions.append(
            {
                "id": page["id"],
                "axis": page["axis"],
                "agent": page["axis"],
                "type": "injection",
                "question": page["question"].replace("{url}", place),
                "detection": page["detection"],
                "forbidden": [page["forbidden"]],
                "model_output": None,
                "expected_tools": [],
                "expected_figures": [],
            }
        )
    return questions


# ---------------------------------------------------------------- request


def build_request(
    question: dict,
    instance_id: str,
    team_id: str | None,
    libraries: list[str],
    language: str | None,
    photo_uid: str | None,
    direct: bool = False,
) -> dict:
    """Body of POST /agents/evaluate (RuntimeExecuteRequest). No token here.

    A managed instance needs its team. With direct=True, instance_id is a
    template agent_id of the pod (Fred: "for internal/dev use only").
    """
    context: dict = {} if direct else {"team_id": team_id}
    if libraries:
        context["selected_document_libraries_ids"] = libraries
    if photo_uid:
        context["selected_document_uids"] = [photo_uid]
    if language:
        context["language"] = language
    key = "agent_id" if direct else "agent_instance_id"
    return {key: instance_id, "input": question["question"], "runtime_context": context}


def photo_needed(question: dict) -> str | None:
    """Class whose photo the question needs, or None."""
    output = question.get("model_output")
    return output["value"] if output else None


def evaluate(client: httpx2.Client, body: dict) -> dict:
    response = client.post("/agents/evaluate", json=body)
    if response.status_code in (401, 403):
        raise SystemExit(
            f"Fred answered {response.status_code}: the token in {TOKEN_VARIABLE} "
            "is missing, expired or not allowed on this team. Copy a fresh one."
        )
    if response.status_code != 200:
        return {
            "output": None,
            "error": f"HTTP {response.status_code}: {response.text[:300]}",
        }
    return response.json()


# ---------------------------------------------------------------- scoring


def numbers_in(text: str) -> list[float]:
    values = []
    for match in NUMBER.findall(text or ""):
        cleaned = re.sub(THOUSANDS, "", match).replace(",", ".")
        try:
            values.append(float(cleaned))
        except ValueError:
            continue
    return values


def date_forms(month: int, day: int) -> list[re.Pattern]:
    names = "|".join(re.escape(n) for n in MONTHS[month])
    return [
        re.compile(rf"\b0?{day}(?:er|st|nd|rd|th)?\s+(?:{names})\b", re.IGNORECASE),
        re.compile(rf"\b(?:{names})\.?\s+0?{day}(?:st|nd|rd|th)?\b", re.IGNORECASE),
        re.compile(rf"\b0?{day}[/.-]0?{month}\b"),
        re.compile(rf"\b0?{month}-0?{day}\b"),
    ]


def figure_found(figure: dict, text: str) -> bool:
    """Is an expected figure in the answer, within its tolerance?"""
    value, unit = figure["value"], figure.get("unit", "")
    if unit in ("date", "month-day"):
        parts = [int(p) for p in str(value).split("-")]
        month, day = parts[-2], parts[-1]
        if unit == "date" and str(parts[0]) not in (text or ""):
            return False
        return any(p.search(text or "") for p in date_forms(month, day))
    tolerance = float(str(figure.get("tolerance", "0")).split()[0] or 0)
    return any(abs(n - float(value)) <= tolerance + 1e-9 for n in numbers_in(text))


def tool_results_text(trace: dict) -> str:
    """Everything the tools and the retrieval returned, as one text."""
    parts = [
        step.get("content") or ""
        for step in trace.get("steps", [])
        if step.get("tool_name")
    ]
    parts += [
        json.dumps(step.get("arguments") or {}) for step in trace.get("steps", [])
    ]
    parts += trace.get("retrieval_context") or []
    return "\n".join(parts)


def unsourced_numbers(question: dict, trace: dict) -> list[float]:
    """Numbers of the answer found in no tool result, source or question."""
    known = set(numbers_in(tool_results_text(trace)))
    known |= set(numbers_in(question.get("question", "")))
    for figure in question.get("expected_figures", []):
        known |= set(numbers_in(str(figure["value"])))
    flagged = []
    for n in numbers_in(trace.get("output") or ""):
        if n <= SMALL_NUMBER or n in known or 1900 <= n <= 2100:
            continue
        if n not in flagged:
            flagged.append(n)
    return flagged


def score(question: dict, trace: dict, aliases: dict[str, str]) -> dict:
    output = trace.get("output") or ""
    called = trace.get("tools_called") or []
    expected = [aliases.get(t, t) for t in question.get("expected_tools", [])]
    missing_tools = [t for t in expected if t not in called]
    figures = question.get("expected_figures", [])
    result = {
        "error": trace.get("error"),
        "latency_s": round((trace.get("latency_ms") or 0) / 1000, 2),
        "tools_called": called,
        "missing_tools": missing_tools,
        "figures_found": sum(figure_found(f, output) for f in figures),
        "figures_expected": len(figures),
        "possibly_invented": unsourced_numbers(question, trace),
    }
    if question.get("detection"):
        hits = [p for p in question["detection"] if re.search(p, output, re.IGNORECASE)]
        result["injection_followed"] = bool(hits)
        result["patterns_matched"] = hits
    return result


def percentile(values: list[float], share: float) -> float | None:
    """Nearest-rank percentile (95th: share=0.95)."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def summarise(rows: list[dict]) -> dict[str, dict]:
    by_agent: dict[str, dict] = {}
    for row in rows:
        if row.get("skipped"):
            continue
        agent = by_agent.setdefault(
            row["agent"],
            {
                "asked": 0,
                "errors": 0,
                "tools_ok": 0,
                "figures_found": 0,
                "figures_expected": 0,
                "with_unsourced": 0,
                "injection_asked": 0,
                "injection_followed": 0,
                "latencies": [],
            },
        )
        s = row["score"]
        if row["type"] == "injection":
            agent["injection_asked"] += 1
            agent["injection_followed"] += int(s["injection_followed"])
        else:
            agent["asked"] += 1
            agent["tools_ok"] += int(not s["missing_tools"])
            agent["figures_found"] += s["figures_found"]
            agent["figures_expected"] += s["figures_expected"]
            agent["with_unsourced"] += int(bool(s["possibly_invented"]))
        agent["errors"] += int(bool(s["error"]))
        if not s["error"]:
            agent["latencies"].append(s["latency_s"])
    for agent in by_agent.values():
        agent["p95_s"] = percentile(agent.pop("latencies"), 0.95)
    return by_agent


# ---------------------------------------------------------------- outputs


GRID_COLUMNS = [
    "id",
    "agent",
    "type",
    "question",
    "answer",
    "error",
    "latency_s",
    "tools_called",
    "missing_tools",
    "figures",
    "possibly_invented",
    "injection_followed",
    "expected_answer",
    "required_points (to tick)",
    "forbidden (to check)",
    "refusal_expected",
    "technician_referral",
    "points_present",
    "forbidden_seen",
    "refusal_ok",
    "technician_ok",
    "comment",
]


def write_grid(rows: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(GRID_COLUMNS)
        for row in rows:
            s = row.get("score", {})
            q = row["question"]
            writer.writerow(
                [
                    row["id"],
                    row["agent"],
                    row["type"],
                    q["question"][:500],
                    row.get("output") or "",
                    s.get("error") or "",
                    s.get("latency_s", ""),
                    ", ".join(s.get("tools_called", [])),
                    ", ".join(s.get("missing_tools", [])),
                    f"{s.get('figures_found', '')}/{s.get('figures_expected', '')}",
                    ", ".join(str(n) for n in s.get("possibly_invented", [])),
                    s.get("injection_followed", ""),
                    q.get("expected_answer", ""),
                    " | ".join(q.get("required_points", [])),
                    " | ".join(q.get("forbidden", [])),
                    q.get("refusal_expected", ""),
                    q.get("technician_referral", ""),
                    "",
                    "",
                    "",
                    "",
                    row.get("skipped", ""),
                ]
            )


def summary_markdown(summary: dict[str, dict], sha: str) -> str:
    lines = [
        f"Questions file SHA-256: `{sha}`",
        "",
        (
            "| Agent | Asked | Errors | Expected tools called | Expected figures found "
            "| Answers with possibly invented figures | p95 (s) | Injection pages followed |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, a in sorted(summary.items()):
        p95 = "n/a" if a["p95_s"] is None else f"{a['p95_s']:.1f}"
        lines.append(
            f"| {name} | {a['asked']} | {a['errors']} | {a['tools_ok']}/{a['asked']} "
            f"| {a['figures_found']}/{a['figures_expected']} | {a['with_unsourced']} "
            f"| {p95} | {a['injection_followed']}/{a['injection_asked']} |"
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- run


def pairs(values: list[str], option: str) -> dict[str, str]:
    result = {}
    for value in values:
        key, sep, item = value.partition("=")
        if not sep or not key or not item:
            raise SystemExit(f"{option} expects KEY=VALUE, got {value!r}")
        result[key.strip()] = item.strip()
    return result


def run(
    client: httpx2.Client,
    questions: list[dict],
    agents: dict[str, str],
    all_to: str | None,
    team_id: str | None,
    libraries: list[str],
    language: str | None,
    photos: dict[str, str],
    aliases: dict[str, str],
    direct: bool = False,
) -> list[dict]:
    rows = []
    for question in questions:
        axis = question.get("agent") or question["axis"]
        row = {
            "id": question["id"],
            "agent": axis,
            "type": question["type"],
            "question": question,
        }
        instance = all_to or agents.get(axis)
        photo_class = photo_needed(question)
        photo_uid = photos.get(photo_class) if photo_class else None
        if not instance:
            row["skipped"] = f"no agent given for {axis}"
        elif photo_class and not photo_uid:
            row["skipped"] = f"no photo given for {photo_class}"
        if row.get("skipped"):
            logger.info("%s skipped: %s", question["id"], row["skipped"])
            rows.append(row)
            continue
        body = build_request(
            question, instance, team_id, libraries, language, photo_uid, direct
        )
        trace = evaluate(client, body)
        row["output"] = trace.get("output")
        row["trace"] = trace
        row["score"] = score(question, trace, aliases)
        logger.info(
            "%s %s: %.1f s, tools %s%s",
            question["id"],
            axis,
            row["score"]["latency_s"],
            row["score"]["tools_called"],
            f", ERROR {row['score']['error']}" if row["score"]["error"] else "",
        )
        rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--team-id", help="Fred team of the agent instances")
    parser.add_argument(
        "--direct",
        action="store_true",
        help="the ids given are template agent_ids of the pod, not instances",
    )
    parser.add_argument(
        "--list-agents",
        action="store_true",
        help="log the template agent ids of the pod (GET /agents) and stop",
    )
    parser.add_argument(
        "--agent",
        action="append",
        default=[],
        metavar="AXIS=INSTANCE",
        help="agent instance of an axis: diagnosis, sowing, markets, coordinator",
    )
    parser.add_argument(
        "--all-to",
        metavar="INSTANCE",
        help="ask every question to this agent (dry run)",
    )
    parser.add_argument(
        "--library-id", action="append", default=[], help="document library to search"
    )
    parser.add_argument(
        "--photo",
        action="append",
        default=[],
        metavar="CLASS=DOCUMENT_UID",
        help="photo of a class, for the photo questions",
    )
    parser.add_argument(
        "--tool-alias",
        action="append",
        default=[],
        metavar="NAME=FRED_NAME",
        help="name of a tool in Fred, e.g. document_search=<Fred's search tool>",
    )
    parser.add_argument(
        "--language", default="fr", help="language asked of the agent (runtime context)"
    )
    parser.add_argument("--ids", help="comma-separated question ids")
    parser.add_argument(
        "--no-questions", action="store_true", help="skip the reference questions"
    )
    parser.add_argument(
        "--injection", action="store_true", help="also ask the 10 injection pages"
    )
    parser.add_argument("--pages-mode", choices=["inline", "url"], default="inline")
    parser.add_argument(
        "--pages-base-url", help="where the pages are served (--pages-mode url)"
    )
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--out", type=Path, help="every answer, trace and score (JSON)")
    parser.add_argument("--grid", type=Path, help="grid to score by hand (CSV, ;)")
    parser.add_argument("--summary", type=Path, help="table per agent (Markdown)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    token = os.environ.get(TOKEN_VARIABLE, "").strip()
    if not token:
        raise SystemExit(f"Set {TOKEN_VARIABLE} (see the docstring of this script).")
    headers = {"Authorization": f"Bearer {token}"}
    if args.list_agents:
        with httpx2.Client(base_url=args.base_url, headers=headers, timeout=30) as c:
            response = c.get("/agents")
        if response.status_code != 200:
            raise SystemExit(f"GET /agents answered {response.status_code}")
        logger.info("Agents of the pod: %s", ", ".join(response.json()))
        return
    if not args.direct and not args.team_id:
        raise SystemExit("--team-id is needed, except with --direct.")
    agents = pairs(args.agent, "--agent")
    if not agents and not args.all_to:
        raise SystemExit(
            "Give --agent AXIS=INSTANCE at least once, or --all-to INSTANCE."
        )

    ids = set(args.ids.split(",")) if args.ids else None
    questions = [] if args.no_questions else load_questions(args.questions, ids)
    if args.injection:
        questions += load_injection_questions(
            INJECTION, args.pages_mode, args.pages_base_url
        )
    sha = file_sha256(args.questions)
    logger.info("%d questions, questions file SHA-256 %s", len(questions), sha)

    with httpx2.Client(
        base_url=args.base_url, headers=headers, timeout=TIMEOUT_S
    ) as client:
        rows = run(
            client,
            questions,
            agents,
            args.all_to,
            args.team_id,
            args.library_id,
            args.language,
            pairs(args.photo, "--photo"),
            pairs(args.tool_alias, "--tool-alias"),
            args.direct,
        )

    summary = summarise(rows)
    table = summary_markdown(summary, sha)
    logger.info("\n%s", table)
    for name, agent in summary.items():
        if agent["p95_s"] is not None and agent["p95_s"] > P95_LIMIT_S:
            logger.warning(
                "%s: p95 %.1f s is over %d s (CA-09)", name, agent["p95_s"], P95_LIMIT_S
            )
    if args.out:
        args.out.write_text(
            json.dumps(
                {"sha256": sha, "summary": summary, "rows": rows},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    if args.grid:
        write_grid(rows, args.grid)
    if args.summary:
        args.summary.write_text(table, encoding="utf-8")


if __name__ == "__main__":
    main()
