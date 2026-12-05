"""The UML deliverable uses the same identifiers in its diagrams, its
traceability document and the code (Livrable 2 rule)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UML_DIR = ROOT / "docs" / "uml"
TRACEABILITY = (UML_DIR / "tracabilite.md").read_text(encoding="utf-8")
DIAGRAMS = {
    path.name: path.read_text(encoding="utf-8") for path in UML_DIR.glob("*.puml")
}

# Highest identifier of each kind in the specification v4.1 (Livrable 1).
LAST_ID = {"BU": 12, "EF": 24, "ENF": 13, "CA": 14, "OS": 7}

# Requirements checked by each acceptance criterion, specification v4.1
# section 4.4. CA-14 covers every requirement.
CRITERION_REQUIREMENTS = {
    "CA-01": {"EF-01"},
    "CA-02": {"EF-08", "EF-09", "EF-10", "ENF-01"},
    "CA-03": {"EF-02", "EF-09", "EF-11"},
    "CA-04": {"EF-12", "EF-13", "EF-14"},
    "CA-05": {"EF-15", "EF-16", "EF-17"},
    "CA-06": {"EF-18"},
    "CA-07": {"EF-19", "EF-20", "EF-21", "EF-22"},
    "CA-08": {"EF-23", "EF-24"},
    "CA-09": {"EF-03", "EF-04", "EF-05", "ENF-05"},
    "CA-10": {"ENF-06"},
    "CA-11": {"EF-03", "EF-07"},
    "CA-12": {"ENF-07", "ENF-08", "ENF-13"},
    "CA-13": {"EF-06", "ENF-03"},
}

ID_PATTERN = re.compile(r"\b(BU|EF|ENF|CA|OS|CU)-(\d+)\b")
PYTHON_MODULE = re.compile(r"`([\w/]+\.py)`")
CLASS_PATTERN = re.compile(
    r"^\s*(?:abstract class|class|interface|enum)\s+(\w+)(.*)$", re.MULTILINE
)


def table(section_number: int) -> list[list[str]]:
    """Rows of the first table of a numbered section, header excluded."""
    match = re.search(
        rf"^## {section_number}\. .*?$(.*?)(?=^## |\Z)",
        TRACEABILITY,
        re.MULTILINE | re.DOTALL,
    )
    assert match, f"section {section_number} missing"
    rows: list[list[str]] = []
    for line in match.group(1).strip().splitlines():
        if rows and not line.startswith("|"):
            break
        if line.startswith("|"):
            rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows[2:]


def ids(text: str, kind: str) -> set[str]:
    return {f"{k}-{n}" for k, n in ID_PATTERN.findall(text) if k == kind}


def names(cell: str) -> list[str]:
    return [name.strip(" `") for name in cell.split(",") if name.strip()]


CATALOGUE = {row[0]: row for row in table(3)}


def test_use_cases_of_the_diagrams_are_the_catalogue_numbered_without_gaps():
    in_diagrams = set().union(*(ids(text, "CU") for text in DIAGRAMS.values()))

    expected = {f"CU-{n:02d}" for n in range(1, len(CATALOGUE) + 1)}
    assert in_diagrams == set(CATALOGUE) == expected


def test_identifiers_stay_within_the_specification():
    every_text = TRACEABILITY + "".join(DIAGRAMS.values())

    for kind, number in ID_PATTERN.findall(every_text):
        # Objectives are written OS-1 to OS-7 in the specification.
        digits = 1 if kind == "OS" else 2
        assert len(number) == digits, f"{kind}-{number}: {digits} digit(s) expected"
        if kind in LAST_ID:
            assert 1 <= int(number) <= LAST_ID[kind], f"{kind}-{number} unknown"


def test_every_functional_requirement_has_a_use_case_and_a_class():
    rows = {row[0]: row for row in table(5)}

    assert set(rows) == {f"EF-{n:02d}" for n in range(1, LAST_ID["EF"] + 1)}
    for requirement, use_cases, classes in rows.values():
        assert ids(use_cases, "CU") <= set(CATALOGUE), requirement
        assert ids(use_cases, "CU"), f"{requirement} has no use case"
        assert classes, f"{requirement} has no class"
        for use_case in ids(use_cases, "CU"):
            assert requirement in ids(CATALOGUE[use_case][5], "EF"), use_case


def test_criteria_of_a_use_case_follow_from_its_requirements_or_needs():
    needs_criteria = {row[0]: ids(row[3], "CA") for row in table(4)}

    for use_case, row in CATALOGUE.items():
        requirements = ids(row[5], "EF") | ids(row[5], "ENF")
        from_needs = set().union(*(needs_criteria[n] for n in ids(row[4], "BU")))
        for criterion in ids(row[6], "CA"):
            justified = CRITERION_REQUIREMENTS.get(criterion, set()) & requirements
            assert justified or criterion in from_needs, f"{use_case}: {criterion}"


def test_need_matrix_lists_the_use_cases_of_each_need():
    for need, _, use_cases, _ in table(4):
        expected = {cu for cu, row in CATALOGUE.items() if need in ids(row[4], "BU")}
        assert ids(use_cases, "CU") == expected, need


def test_every_class_of_the_diagrams_is_traced_to_the_code():
    traced = {name for row in table(6) for name in names(row[0])}
    declared = {
        name
        for text in DIAGRAMS.values()
        for name, rest in CLASS_PATTERN.findall(text)
        if "voir diagramme" not in rest
    }

    assert declared == traced


def test_implemented_classes_exist_in_the_code():
    for classes, _, location, status in table(6):
        module = PYTHON_MODULE.fullmatch(location)
        if status != "implémenté" or module is None:
            continue
        source = (ROOT / module.group(1)).read_text(encoding="utf-8")
        for name in names(classes):
            # An MCP server of the diagrams is a module holding a FastMCP instance.
            if name.endswith("Server"):
                assert "FastMCP(name=" in source, name
                continue
            assert re.search(rf"^class {name}\b", source, re.MULTILINE), name


def test_implemented_tools_exist_in_their_server():
    locations = {row[0]: row[2].strip("`") for row in table(6)}

    for tool, server, status, _, _ in table(7):
        if status != "implémenté":
            continue
        source = (ROOT / locations[server]).read_text(encoding="utf-8")
        assert f'@mcp.tool(name="{tool.strip("`")}")' in source, tool
