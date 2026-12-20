"""Zone profiles: every brick reads them, so a typo must fail here, not later.

A misspelt commune gives an empty rainfall series without any error, hence
the checks on names and counts.
"""

from pathlib import Path

import pytest
import yaml

ZONES = Path(__file__).resolve().parents[2] / "config" / "zones"
PROFILES = sorted(ZONES.glob("*.yaml"))

CRITERION_FIELDS = {
    "name",
    "reference",
    "search_from",
    "search_to",
    "window_days",
    "window_threshold_mm",
    "check_days",
    "max_dry_spell_days",
    "wet_day_mm",
    "onset_day",
}
PROJECT_CROPS = {"maize", "sorghum", "cowpea", "cassava"}


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def communes(profile: dict) -> list[str]:
    return [name for names in profile["communes"].values() for name in names]


def test_profiles_exist():
    assert [p.name for p in PROFILES] == ["zone-a.yaml"]


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_profile_id_matches_the_file_name(path):
    assert load(path)["zone"]["id"] == path.stem


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_communes_are_unique(path):
    names = communes(load(path))
    assert len(names) == len(set(names))


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_onset_criterion_is_complete(path):
    criterion = load(path)["onset_criterion"]
    assert set(criterion) == CRITERION_FIELDS
    assert criterion["onset_day"] in {"first_day_of_window", "threshold_day"}


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_sowing_window_is_complete(path):
    section = load(path)["sowing_window"]
    assert set(section) == {
        "reference_years",
        "end_percentile",
        "risk_days",
        "max_dry_spell_days",
        "min_years",
        "second_onset_method",
    }
    years = section["reference_years"]
    assert years["first"] < years["last"]
    # The second method only changes values of the onset criterion.
    assert set(section["second_onset_method"]) <= CRITERION_FIELDS


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_season_end_is_complete(path):
    section = load(path).get("season_end")
    if section is None:
        pytest.skip("zone without an end-of-rains criterion")
    assert set(section) == {
        "name",
        "reference",
        "search_from",
        "dry_days",
        "dry_day_mm",
    }
    assert section["dry_days"] > 0


def test_zone_a_crops_have_a_cycle():
    # The loader needs xclim (rainfall group); the other checks here do not.
    pytest.importorskip("xclim")
    from agritech.sowing.zone_profile import load_zone_profile

    profile = load_zone_profile()
    assert {c.id for c in profile.crops} == {"maize", "sorghum", "cowpea", "cassava"}
    assert profile.find_crop("Maize").cycle_days == 120
    assert profile.season_end.dry_days == 20


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_crop_suitability_is_complete(path):
    section = load(path).get("crop_suitability")
    if section is None:
        pytest.skip("zone without crop suitability")
    years = section["reference_years"]
    assert years["first"] < years["last"]
    assert set(section["growing_season_months"]) <= set(range(1, 13))
    for layer in ("soil_ph", "rainfall", "temperature"):
        assert {"file", "name", "url", "as_of"} <= set(section[layer]), layer
        assert "CC BY" in section[layer]["name"], layer


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_crop_ranges_are_ordered(path):
    for crop in load(path)["crops"]:
        low, high = crop["water_need_mm"]
        assert low <= high, f"{crop['id']} water_need_mm"


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_soil_ph_is_not_in_the_zone_profile(path):
    # pH does not depend on the place: its single source is config/crops/ecocrop.yaml.
    for crop in load(path)["crops"]:
        assert "optimal_ph" not in crop, crop["id"]


@pytest.mark.parametrize("path", PROFILES, ids=lambda p: p.stem)
def test_sources_carry_a_licence(path):
    for name, source in load(path)["sources"].items():
        # Selling costs cite several sources, each under its own licence.
        if "references" in source:
            for key, reference in source["references"].items():
                assert reference.get("licence"), f"{name}.{key}"
        else:
            assert source.get("licence"), name


def test_zone_a_has_the_27_northern_communes():
    profile = load(ZONES / "zone-a.yaml")
    # The 8.7 N line gives exactly these four departments (27 communes).
    assert {d: len(n) for d, n in profile["communes"].items()} == {
        "Alibori": 6,
        "Atakora": 9,
        "Borgou": 8,
        "Donga": 4,
    }
    assert {"Segbana", "Kobli", "Parakou", "N'dali"} <= set(communes(profile))


def test_zone_a_has_the_four_project_crops():
    profile = load(ZONES / "zone-a.yaml")
    assert {crop["id"] for crop in profile["crops"]} == PROJECT_CROPS
