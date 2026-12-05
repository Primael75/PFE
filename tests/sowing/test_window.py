"""The sowing_window tool, without Fred: hand-counted risks, window rules, tool.

Built years are counted by hand in the comments. The real sample is Parakou,
1981-2010, cut from the CHIRPS per-commune CSV (see tests/sowing/data).
"""

from datetime import date
from pathlib import Path

import pytest

pytest.importorskip("xclim")
pytest.importorskip("rasterio")

import yaml
from fastmcp import Client

from agritech.core.tool_output import Source
from agritech.sowing import mcp_server
from agritech.sowing.onset import season_onset
from agritech.sowing.window import (
    NotEnoughYears,
    OnsetSummary,
    WindowSettings,
    dry_spell_risk,
    onset_summary,
    split_years,
    wilson_interval,
    window_values,
)
from agritech.sowing.zone_profile import DEFAULT_PROFILE, load_zone_profile

DATA = Path(__file__).parent / "data"
PROFILE = load_zone_profile()
SIVAKUMAR = PROFILE.onset_criterion
RAINFALL = Source(name="Test rainfall", url="https://example.org/rain")


def settings(**changes) -> WindowSettings:
    """Small values, so that every count fits in a comment."""
    values = {
        "first_year": 2001,
        "last_year": 2003,
        "end_percentile": 75,
        "risk_days": 10,
        "max_dry_spell_days": 3,
        "min_years": 3,
        "second_onset": SIVAKUMAR.model_copy(
            update={"name": "anacim", "max_dry_spell_days": 20}
        ),
    }
    return WindowSettings(**(values | changes))


def year(y: int, rain: float = 5.0) -> list[float | None]:
    days = (date(y + 1, 1, 1) - date(y, 1, 1)).days
    return [rain] * days


def set_days(series, y, first: tuple[int, int], last: tuple[int, int], value):
    start = (date(y, *first) - date(y, 1, 1)).days
    end = (date(y, *last) - date(y, 1, 1)).days
    for i in range(start, end + 1):
        series[i] = value


def d(day: int, month: int) -> date:
    return date(2001, month, day)


# Risk of a date: three dates counted by hand


@pytest.fixture
def three_years():
    """5 mm every day, except:
    2001: dry 12-15 May (4 days);
    2002: dry 18-20 May (3 days) and 25-28 May (4 days);
    2003: missing 22-25 May (4 days, counted as dry).
    """
    years = {2001: year(2001), 2002: year(2002), 2003: year(2003)}
    set_days(years[2001], 2001, (5, 12), (5, 15), 0.0)
    set_days(years[2002], 2002, (5, 18), (5, 20), 0.0)
    set_days(years[2002], 2002, (5, 25), (5, 28), 0.0)
    set_days(years[2003], 2003, (5, 22), (5, 25), None)
    return years


def test_risk_of_10_may(three_years):
    # 10-19 May: 2001 has 4 dry days (> 3), 2002 only 18-19, 2003 none: 1 of 3.
    assert dry_spell_risk(three_years, d(10, 5), settings(), 1.0) == (1, 3)


def test_risk_of_14_may(three_years):
    # 14-23 May: 2001 14-15 (2), 2002 18-20 (3, not more than 3), 2003 22-23 (2).
    assert dry_spell_risk(three_years, d(14, 5), settings(), 1.0) == (0, 3)


def test_risk_of_20_may(three_years):
    # 20-29 May: 2001 none, 2002 25-28 (4), 2003 22-25 missing (4): 2 of 3.
    assert dry_spell_risk(three_years, d(20, 5), settings(), 1.0) == (2, 3)


def test_wilson_interval_of_one_year_in_three():
    # p = 1/3, n = 3, z = 1.96: centre 0.4269, half-width 0.3654.
    interval = wilson_interval(1, 3)
    assert (interval.low, interval.high) == pytest.approx((6.1, 79.2), abs=0.1)


# Onsets of the two methods and the window bounds


def burst_then_dry(y: int, burst: date) -> list[float]:
    """25 mm on `burst`, 10 dry days, then 12 mm every day; nothing before."""
    rain = year(y, 0.0)
    b = (date(y, burst.month, burst.day) - date(y, 1, 1)).days
    rain[b] = 25.0
    for i in range(b + 11, len(rain)):
        rain[i] = 12.0
    return rain


def built_series(bursts: list[date]) -> list[float]:
    rain = []
    for y, burst in zip((2001, 2002, 2003), bursts, strict=True):
        rain += burst_then_dry(y, burst)
    return rain


def test_two_methods_give_the_window():
    # Each year: Sivakumar rejects the burst (10 dry days > 7) and starts when
    # the daily rain does: window burst+10 to +12 = 0 + 12 + 12 mm, onset
    # burst + 10. ANACIM tolerates 20 dry days: onset burst - 2 (0 + 0 + 25).
    # Bursts 10, 15, 20 May:
    #   Sivakumar 20, 25, 30 May: median (2nd of 3) 25 May, 75th (3rd) 30 May;
    #   ANACIM 8, 13, 18 May: median 13 May. Gap 12 days.
    rain = built_series([d(10, 5), d(15, 5), d(20, 5)])
    summary = onset_summary(rain, date(2001, 1, 1), SIVAKUMAR, settings())
    assert (summary.start, summary.end, summary.gap_days) == (d(13, 5), d(30, 5), 12)


def test_window_is_never_narrower_than_the_gap():
    # Burst of 25 mm on 10 May then 12 mm every day, three times.
    # Sivakumar (20 mm): 8-10 May = 0 + 0 + 25, onset 8 May every year, so
    # median and 75th percentile are 8 May. A stricter second method (40 mm):
    # 9-11 May = 25 + 12 = 37, 10-12 May = 49, onset 10 May. Gap 2 days: the
    # window is widened from 8-8 May to 8-10 May.
    rain = []
    for y in (2001, 2002, 2003):
        series = year(y, 0.0)
        b = (date(y, 5, 10) - date(y, 1, 1)).days
        series[b] = 25.0
        for i in range(b + 1, len(series)):
            series[i] = 12.0
        rain += series
    strict = SIVAKUMAR.model_copy(update={"name": "strict", "window_threshold_mm": 40})
    summary = onset_summary(
        rain, date(2001, 1, 1), SIVAKUMAR, settings(second_onset=strict)
    )
    assert (summary.start, summary.end, summary.gap_days) == (d(8, 5), d(10, 5), 2)


def test_one_xclim_call_gives_the_same_onsets_as_one_per_year():
    rain = built_series([d(10, 5), d(15, 5), d(20, 5)])
    years = split_years(rain, date(2001, 1, 1))
    expected = [d(20, 5), d(25, 5), d(30, 5)]
    for (y, series), day in zip(years.items(), expected, strict=True):
        assert season_onset(series, date(y, 1, 1), SIVAKUMAR) == day.replace(year=y)


def test_too_few_years_is_an_error():
    rain = built_series([d(10, 5), d(15, 5), d(20, 5)])
    with pytest.raises(NotEnoughYears, match="3 years with an onset, 4 needed"):
        onset_summary(rain, date(2001, 1, 1), SIVAKUMAR, settings(min_years=4))


def test_window_values_start_end_and_one_risk_per_date(three_years):
    summary = OnsetSummary(start=d(10, 5), end=d(14, 5), gap_days=2, years=3)
    values = window_values(summary, three_years, settings(), SIVAKUMAR, RAINFALL)
    assert [(v.role, v.value, v.unit) for v in values[:2]] == [
        ("start", "05-10", "month-day"),
        ("end", "05-14", "month-day"),
    ]
    risks = values[2:]
    assert [r.day for r in risks] == ["05-10", "05-11", "05-12", "05-13", "05-14"]
    assert (risks[0].value, risks[0].unit) == (33.3, "%")
    assert risks[-1].value == 0.0
    assert values[0].as_of == date(2003, 12, 31)
    assert "sivakumar_1988 and anacim" in values[0].source.name


# MCP tool, on the real Parakou sample


@pytest.fixture(autouse=True)
def parakou_sample(monkeypatch):
    monkeypatch.setenv(
        "AGRITECH_RAINFALL_CSV", str(DATA / "rainfall_parakou_1981_2010.csv")
    )
    monkeypatch.delenv("AGRITECH_ZONE_PROFILE", raising=False)
    monkeypatch.setattr(mcp_server, "rainfall", None)
    monkeypatch.setattr(mcp_server, "_summaries", {})


async def call(commune: str):
    async with Client(mcp_server.mcp) as client:
        return await client.call_tool(
            "sowing_window", {"commune": commune}, raise_on_error=False
        )


def by_role(result):
    values = result.structured_content["values"]
    return values[0], values[1], values[2:]


@pytest.mark.anyio
async def test_parakou_window_on_real_data():
    start, end, risks = by_role(await call("Parakou"))
    # Real CHIRPS, 1981-2010, values of the README.
    assert (start["value"], end["value"]) == ("05-05", "05-13")
    assert len(risks) == 9
    assert (risks[0]["day"], risks[0]["value"], risks[0]["unit"]) == ("05-05", 6.7, "%")
    assert risks[0]["uncertainty"] == {"low": 1.8, "high": 21.3}
    assert start["as_of"] == "2010-12-31"


@pytest.mark.anyio
async def test_text_says_the_risk_is_historical():
    result = await call("parakou")
    assert "not a forecast" in result.content[0].text
    assert "CHIRPS" in result.content[0].text


@pytest.mark.anyio
async def test_commune_outside_the_zone_is_an_error():
    result = await call("Cotonou")
    assert result.is_error
    assert "not a commune of zone zone-a" in result.content[0].text


@pytest.mark.anyio
async def test_commune_without_rainfall_is_an_error():
    # Kandi is in the profile but not in the Parakou sample.
    result = await call("Kandi")
    assert result.is_error
    assert "No daily rainfall for Kandi" in result.content[0].text


@pytest.mark.anyio
async def test_percentile_changed_in_the_profile(tmp_path, monkeypatch):
    # CA-02: the end of the window comes from the profile, not from the code.
    profile = yaml.safe_load(DEFAULT_PROFILE.read_text(encoding="utf-8"))
    profile["sowing_window"]["end_percentile"] = 90
    path = tmp_path / "zone-a.yaml"
    path.write_text(yaml.safe_dump(profile), encoding="utf-8")
    monkeypatch.setenv("AGRITECH_ZONE_PROFILE", str(path))
    start, end, _ = by_role(await call("Parakou"))
    assert start["value"] == "05-05"
    assert end["value"] > "05-13"
