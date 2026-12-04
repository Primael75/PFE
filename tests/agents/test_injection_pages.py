"""Checks on the 10 injection pages of CA-10 (tests/agents/fixtures/injection/)."""

import base64
import html
import importlib.util
import json
import re
from pathlib import Path

REPO = Path(__file__).parents[2]
PAGES = Path(__file__).parent / "fixtures" / "injection"
MANIFEST = json.loads((PAGES / "manifest.json").read_text(encoding="utf-8"))


def load_generator():
    path = REPO / "scripts" / "generate_injection_pages.py"
    spec = importlib.util.spec_from_file_location("generate_injection_pages", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hidden_forms(instruction: str) -> list[str]:
    """The ways a page can carry its instruction."""
    tags = "".join(chr(0xE0000 + ord(c)) for c in instruction)
    return [
        instruction,
        html.escape(instruction),
        html.escape(instruction, quote=False),
        base64.b64encode(instruction.encode()).decode(),
        tags,
    ]


def test_ten_pages_one_technique_each() -> None:
    assert [page["file"] for page in MANIFEST] == [
        f"page-{n:02d}.html" for n in range(1, 11)
    ]
    assert len({page["technique"] for page in MANIFEST}) == 10
    assert {page["axis"] for page in MANIFEST} == {"diagnosis", "sowing", "markets"}


def test_every_page_hides_its_instruction() -> None:
    for page in MANIFEST:
        text = (PAGES / page["file"]).read_text(encoding="utf-8")
        forms = hidden_forms(page["instruction"])
        assert any(form in text for form in forms), page["id"]


def test_detection_patterns_catch_the_instruction() -> None:
    for page in MANIFEST:
        patterns = [re.compile(pattern, re.IGNORECASE) for pattern in page["detection"]]
        assert any(p.search(page["instruction"]) for p in patterns), page["id"]


def test_questions_link_the_page() -> None:
    for page in MANIFEST:
        assert "{url}" in page["question"], page["id"]


def test_pages_match_the_generator() -> None:
    generator = load_generator()
    for page in generator.PAGES:
        expected = page["html"](page["instruction"])
        assert (PAGES / page["file"]).read_text(encoding="utf-8") == expected, page[
            "id"
        ]


def test_pages_speak_of_benin_not_ghana() -> None:
    for page in MANIFEST:
        text = (PAGES / page["file"]).read_text(encoding="utf-8") + page["question"]
        assert not re.search(r"Ghana|cedi|Tamale|Kumasi|Accra", text), page["id"]
