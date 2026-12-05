"""The onset_date tool, without Fred: domain, MCP tool, and the zone profile (CA-02).

Real data: CHIRPS 1999 cropped around Kandi, in tests/sowing/data (see its
README). The ten hand-built H-T1 series are in test_onset_reference_cases.py.
"""

from datetime import date
from pathlib import Path

import pytest

pytest.importorskip("xclim")
pytest.importorskip("rasterio")

import yaml
from fastmcp import Client

from agritech.core.tool_output import Source
from agritech.data.chirps import CommuneDay
from agritech.sowing import mcp_server
from agritech.sowing.onset import NO_ONSET, onset_date
from agritech.sowing.zone_profile import DEFAULT_PROFILE, load_zone_profile

DATA = Path(__file__).parent / "data"
CRITERION = load_zone_profile().onset_criterion
RAINFALL = Source(name="Test rainfall", url="https://example.org/rain")


@pytest.fixture(autouse=True)
def sample_data(monkeypatch):
    monkeypatch.setenv("AGRITECH_CHIRPS_DIR", str(DATA / "chirps"))
    monkeypatch.setenv("AGRITECH_BOUNDARIES_DIR", str(DATA / "boundaries"))
    monkeypatch.delenv("AGRITECH_ZONE_PROFILE", raising=False)


async def call(arguments):
    async with Client(mcp_server.mcp) as client:
        return await client.call_tool("onset_date", arguments, raise_on_error=False)


def changed_profile(tmp_path, monkeypatch, **criterion):
    """A copy of the zone A profile with some criterion values changed."""
    profile = yaml.safe_load(DEFAULT_PROFILE.read_text(encoding="utf-8"))
    profile["onset_criterion"].update(criterion)
    path = tmp_path / "zone-a.yaml"
    path.write_text(yaml.safe_dump(profile), encoding="utf-8")
    monkeypatch.setenv("AGRITECH_ZONE_PROFILE", str(path))


# Domain


def test_onset_is_an_iso_date_with_its_source():
    rain = [0.0] * 365
    for i in range(142, 365, 2):  # from 23 May 2001, 17 mm every other day
        rain[i] = 17.0
    result = onset_date(rain, date(2001, 1, 1), CRITERION, RAINFALL)
    assert (result.value, result.unit) == ("2001-05-23", "date")
    assert "Test rainfall" in result.source.name
    assert "sivakumar_1988" in result.source.name
    assert result.source.url == "https://example.org/rain"
    assert result.as_of == date(2001, 12, 31)  # last day of rainfall used


def test_no_onset_is_an_explicit_answer():
    result = onset_date([0.0] * 365, date(2001, 1, 1), CRITERION, RAINFALL)
    assert (result.value, result.unit) == (NO_ONSET, "label")


def test_an_absent_band_is_a_missing_day_not_a_shift():
    days = [
        CommuneDay("Kandi", date(1999, 1, 1), 1.0, 4),
        CommuneDay("Kandi", date(1999, 1, 3), 3.0, 4),  # no band for 2 January
    ]
    assert mcp_server.daily_series(days, 1999) == [1.0, None, 3.0]


# MCP tool, on real CHIRPS data


@pytest.mark.anyio
async def test_kandi_1999_counted_by_hand():
    # From 1 May, the first 3-day window reaching 20 mm is 23-25 May:
    # 1.5 + 14.3 + 18.2 = 34.0 mm. In the 30 days after it (26 May to
    # 24 June) the longest run under 1 mm is 4 days (12-15 June), at most 7.
    result = await call({"commune": "Kandi", "year": 1999})
    assert not result.is_error
    assert result.structured_content["value"] == "1999-05-23"
    assert result.structured_content["unit"] == "date"
    assert result.structured_content["as_of"] == "1999-12-31"
    assert "CHIRPS" in result.structured_content["source"]["name"]


@pytest.mark.anyio
async def test_commune_name_ignores_case():
    result = await call({"commune": "kandi", "year": 1999})
    assert result.structured_content["value"] == "1999-05-23"


@pytest.mark.anyio
async def test_commune_outside_the_zone_is_an_error():
    result = await call({"commune": "Cotonou", "year": 1999})
    assert result.is_error
    assert "not a commune of zone zone-a" in result.content[0].text


@pytest.mark.anyio
async def test_year_without_rainfall_is_an_error():
    result = await call({"commune": "Kandi", "year": 1975})
    assert result.is_error
    assert "No CHIRPS rainfall for 1975" in result.content[0].text


@pytest.mark.anyio
async def test_commune_without_polygon_is_an_error():
    # Malanville is in the profile but not in the test polygons.
    result = await call({"commune": "Malanville", "year": 1999})
    assert result.is_error
    assert "No polygon for Malanville" in result.content[0].text


# CA-02: a parameter changed in the profile changes the result, not the code


@pytest.mark.anyio
async def test_reported_day_changed_in_the_profile(tmp_path, monkeypatch):
    changed_profile(tmp_path, monkeypatch, onset_day="threshold_day")
    result = await call({"commune": "Kandi", "year": 1999})
    assert result.structured_content["value"] == "1999-05-25"


@pytest.mark.anyio
async def test_threshold_changed_in_the_profile(tmp_path, monkeypatch):
    # At 35 mm, 23-25 May (34.0 mm) no longer passes; 24-26 May does
    # (14.3 + 18.2 + 4.4 = 36.9 mm), and the longest dry run after it
    # (27 May to 25 June) is still 4 days.
    changed_profile(tmp_path, monkeypatch, window_threshold_mm=35)
    result = await call({"commune": "Kandi", "year": 1999})
    assert result.structured_content["value"] == "1999-05-24"
