"""sowing_date_check: end of the rains (Sivakumar 1988) and a proposed date, by hand."""

from datetime import date, timedelta
from pathlib import Path

import pytest

pytest.importorskip("xclim")

from fastmcp import Client

from agritech.core.tool_output import Source
from agritech.sowing import mcp_server
from agritech.sowing.date_check import (
    CropCycle,
    SeasonEnd,
    date_check_values,
    season_end,
)
from agritech.sowing.onset import MonthDay
from agritech.sowing.window import OnsetSummary
from agritech.sowing.zone_profile import load_zone_profile

DATA = Path(__file__).parent / "data"
PROFILE = load_zone_profile()
END = SeasonEnd(
    name="sivakumar_1988",
    reference="Sivakumar (1988), p. 298",
    search_from=MonthDay(month=9, day=1),
    dry_days=20,
    dry_day_mm=1.0,
)


def year_of_rain(year: int, last_rain: date, mm: float = 5.0) -> list[float | None]:
    """Rain every day from 1 January to `last_rain`, then nothing."""
    days = (date(year, 12, 31) - date(year, 1, 1)).days + 1
    stop = (last_rain - date(year, 1, 1)).days
    return [mm if i <= stop else 0.0 for i in range(days)]


def put(rain: list, year: int, day: date, mm: float | None) -> None:
    rain[(day - date(year, 1, 1)).days] = mm


# End of the rains, by hand


def test_end_is_the_last_rain_before_20_dry_days():
    # Rain up to 30 September, none after: 1-20 October are dry, so Y = 30 September.
    assert season_end(year_of_rain(2001, date(2001, 9, 30)), 2001, END) == date(
        2001, 9, 30
    )


def test_end_is_not_before_1_september():
    # Rains stopped mid-August: the first date the rule may give is 1 September.
    assert season_end(year_of_rain(2001, date(2001, 8, 15)), 2001, END) == date(
        2001, 9, 1
    )


def test_a_late_shower_moves_the_end():
    # 10 October is wet: 30 September is followed by a wet day within 20 days.
    rain = year_of_rain(2001, date(2001, 9, 30))
    put(rain, 2001, date(2001, 10, 10), 8.0)
    assert season_end(rain, 2001, END) == date(2001, 10, 10)


def test_drizzle_below_1_mm_is_no_rain():
    rain = year_of_rain(2001, date(2001, 9, 30))
    for i in range(1, 21):
        put(rain, 2001, date(2001, 9, 30) + timedelta(days=i), 0.5)
    assert season_end(rain, 2001, END) == date(2001, 9, 30)


def test_missing_days_count_as_dry():
    rain = year_of_rain(2001, date(2001, 10, 31))
    for i in range(1, 21):
        put(rain, 2001, date(2001, 10, 5) + timedelta(days=i), None)
    assert season_end(rain, 2001, END) == date(2001, 10, 5)


def test_no_end_when_rain_goes_on_into_december():
    assert season_end(year_of_rain(2001, date(2001, 12, 20)), 2001, END) is None


# A proposed date, by hand on three built years


def built_years() -> dict[int, list[float | None]]:
    # Rains end on 30 September, 10 and 20 October; 2003 has a dry run of 11
    # days from 10 June (a false start for a sowing on 5 June).
    years = {
        2001: year_of_rain(2001, date(2001, 9, 30)),
        2002: year_of_rain(2002, date(2002, 10, 10)),
        2003: year_of_rain(2003, date(2003, 10, 20)),
    }
    for i in range(11):
        put(years[2003], 2003, date(2003, 6, 10) + timedelta(days=i), 0.0)
    return years


SUMMARY = OnsetSummary(
    start=date(2001, 5, 10), end=date(2001, 5, 20), gap_days=0, years=3
)
MAIZE = CropCycle(id="maize", cycle_days=120, source="FAO sheet")


def check(day: date, crop: CropCycle = MAIZE) -> dict:
    values = date_check_values(
        day,
        crop,
        SUMMARY,
        built_years(),
        PROFILE.sowing_window,
        1.0,
        END,
        Source(name="CHIRPS"),
    )
    return {v.kind: v for v in values}


def test_maize_sown_on_5_june_by_hand():
    found = check(date(2027, 6, 5))
    # Dry run of 11 days after 5 June in 2003 only: 1 year of 3.
    assert (found["risk"].value, found["risk"].unit) == (33.3, "%")
    assert found["position"].value == "after the window (05-10 to 05-20)"
    assert found["cycle_days"].value == 120
    # 5 June + 120 days = 3 October.
    assert found["cycle_end"].value == "10-03"
    # Ends 30 Sept, 10 Oct, 20 Oct: median (2nd of 3) 10 October.
    assert found["season_end"].value == "10-10"
    assert found["margin_days"].value == 7
    # 3 October is after 30 September (2001), before 10 and 20 October.
    assert found["cycle_within_season"].value == 66.7
    assert found["cycle_within_season"].as_of == date(2010, 12, 31)


def test_a_date_in_the_window():
    found = check(date(2001, 5, 15))
    assert found["position"].value == "in the window (05-10 to 05-20)"
    assert found["risk"].value == 0.0


def test_a_cycle_running_into_the_next_year():
    cassava = CropCycle(id="cassava", cycle_days=300, source="FAO")
    found = check(date(2001, 5, 15), cassava)
    assert found["cycle_end"].value == "03-11 of the next year"
    assert found["cycle_within_season"].value == 0.0
    assert found["margin_days"].value < 0


# MCP tool, on the real Parakou sample


@pytest.fixture(autouse=True)
def parakou_sample(monkeypatch):
    monkeypatch.setenv(
        "AGRITECH_RAINFALL_CSV", str(DATA / "rainfall_parakou_1981_2010.csv")
    )
    monkeypatch.delenv("AGRITECH_ZONE_PROFILE", raising=False)
    monkeypatch.setattr(mcp_server, "rainfall", None)
    monkeypatch.setattr(mcp_server, "_summaries", {})


async def call(**arguments):
    async with Client(mcp_server.mcp) as client:
        return await client.call_tool(
            "sowing_date_check", arguments, raise_on_error=False
        )


@pytest.mark.anyio
async def test_parakou_maize_on_5_may_on_real_data():
    result = await call(commune="Parakou", day="05-05", crop="maize")
    found = {v["kind"]: v for v in result.structured_content["values"]}
    assert (found["risk"]["value"], found["risk"]["uncertainty"]) == (
        6.7,
        {"low": 1.8, "high": 21.3},
    )
    assert found["position"]["value"] == "in the window (05-05 to 05-13)"
    assert found["cycle_end"]["value"] == "09-02"
    assert found["season_end"]["value"] == "10-31"
    assert found["margin_days"]["value"] == 59
    assert found["cycle_within_season"]["value"] == 100.0
    text = result.content[0].text
    assert "not a forecast" in text and "Sivakumar" in text


@pytest.mark.anyio
async def test_full_date_is_read_as_a_calendar_day():
    result = await call(commune="parakou", day="2027-06-20", crop="Maize")
    found = {v["kind"]: v for v in result.structured_content["values"]}
    assert found["position"]["value"] == "after the window (05-05 to 05-13)"
    assert found["cycle_end"]["value"] == "10-18"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"commune": "Cotonou", "day": "05-05", "crop": "maize"}, "not a commune"),
        ({"commune": "Parakou", "day": "05-05", "crop": "rice"}, "not a crop"),
        ({"commune": "Parakou", "day": "05-40", "crop": "maize"}, "not a date"),
        ({"commune": "Parakou", "day": "soon", "crop": "maize"}, "not a date"),
        ({"commune": "Kandi", "day": "05-05", "crop": "maize"}, "No daily rainfall"),
    ],
)
async def test_errors(arguments, message):
    result = await call(**arguments)
    assert result.is_error
    assert message in result.content[0].text
