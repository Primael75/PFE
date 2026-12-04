"""EcoCrop requirements: the suitability tool trusts these ranges blindly.

A swapped minimum and maximum would silently rate every crop unsuitable, so
the order of each range is checked here.
"""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ECOCROP = ROOT / "config" / "crops" / "ecocrop.yaml"
SHEET = ROOT / "docs" / "data" / "ecocrop-parameters.md"
PROJECT_CROPS = {"maize", "sorghum", "cowpea", "cassava"}
RANGES = ("temperature_c", "rainfall_mm", "soil_ph")
BOUNDS = ("absolute_min", "optimal_min", "optimal_max", "absolute_max")


def load() -> dict:
    return yaml.safe_load(ECOCROP.read_text(encoding="utf-8"))


def test_every_project_crop_has_a_record():
    assert set(load()["crops"]) == PROJECT_CROPS


def test_ranges_are_complete_and_ordered():
    for crop, values in load()["crops"].items():
        for factor in RANGES:
            bounds = [values[factor][name] for name in BOUNDS]
            assert bounds == sorted(bounds), f"{crop} {factor}: {bounds}"
        cycle = values["cycle_days"]
        assert 0 < cycle["min"] <= cycle["max"], crop


def test_each_record_is_cited_in_the_data_sheet():
    sheet = SHEET.read_text(encoding="utf-8")
    for crop, values in load()["crops"].items():
        records = [values] + (
            [values["rainfall_record"]] if "rainfall_record" in values else []
        )
        for record in records:
            assert f"EcoCrop {record['ecocrop_id']}" in sheet, crop
            assert record["url"].endswith(f"id={record['ecocrop_id']}"), crop
