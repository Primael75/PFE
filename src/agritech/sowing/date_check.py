"""A sowing date proposed by the user, judged on past rainfall (EF-10).

Domain code, no I/O. For one commune, one calendar day and one crop:
the false-start risk of that day (the rule of `sowing_window`), where it lies
against the window, and whether the crop cycle ends before the rains end.

End of the rains, Sivakumar (1988), p. 298: "The date of ending of rains (Y)
is taken as that date after 1 September following which no rain occurs over
a period of 20 days." All values come from the zone profile.
"""

from collections.abc import Mapping, Sequence
from datetime import date, timedelta

from pydantic import BaseModel, ConfigDict, NonNegativeFloat, PositiveInt

from agritech.core.tool_output import Source, SourcedValue
from agritech.sowing.onset import MonthDay
from agritech.sowing.window import (
    OnsetSummary,
    WindowSettings,
    calendar_day,
    dry_spell_risk,
    nearest_rank,
    wilson_interval,
)


class SeasonEnd(BaseModel):
    """End of the rains: the first day from `search_from` after which
    `dry_days` days in a row each get less than `dry_day_mm`."""

    model_config = ConfigDict(frozen=True)

    name: str
    reference: str
    search_from: MonthDay
    dry_days: PositiveInt
    dry_day_mm: NonNegativeFloat


class CropCycle(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    cycle_days: PositiveInt
    source: str


class DateCheckValue(SourcedValue):
    """One finding about the proposed date."""

    # risk, position, cycle_days, cycle_end, season_end, margin_days or
    # cycle_within_season.
    kind: str


def season_end(rain: Sequence[float | None], year: int, end: SeasonEnd) -> date | None:
    """End of the rains in one year, `rain` holding the year from 1 January.

    A missing day counts as dry, as in the onset criterion. None when no such
    day is found with its whole dry period inside the year.
    """
    first = end.search_from.in_year(year)
    day = first
    last_possible = date(year, 12, 31) - timedelta(days=end.dry_days)
    while day <= last_possible:
        start = (day - date(year, 1, 1)).days + 1
        following = rain[start : start + end.dry_days]
        if len(following) == end.dry_days and all(
            v is None or v < end.dry_day_mm for v in following
        ):
            return day
        day += timedelta(days=1)
    return None


def date_check_values(
    day: date,
    crop: CropCycle,
    summary: OnsetSummary,
    rain_by_year: Mapping[int, Sequence[float | None]],
    settings: WindowSettings,
    wet_day_mm: float,
    end: SeasonEnd,
    rainfall: Source,
) -> list[DateCheckValue]:
    """The findings about sowing `crop` on calendar day `day` (any year)."""
    day = calendar_day(day)
    as_of = date(settings.last_year, 12, 31)
    years = f"{settings.first_year}-{settings.last_year}"
    risk_source = Source(
        name=(
            f"{rainfall.name}, {years}; false start: dry run of more than "
            f"{settings.max_dry_spell_days} days in the {settings.risk_days} "
            "days after sowing"
        ),
        url=rainfall.url,
    )
    end_source = Source(
        name=f"{rainfall.name}, {years}; end of the rains: {end.reference}",
        url=rainfall.url,
    )
    crop_source = Source(name=f"zone profile, crop {crop.id}: {crop.source}")

    failures, counted = dry_spell_risk(rain_by_year, day, settings, wet_day_mm)
    values = [
        DateCheckValue(
            kind="risk",
            value=round(100 * failures / counted, 1),
            unit="%",
            source=risk_source,
            as_of=as_of,
            uncertainty=wilson_interval(failures, counted),
        ),
        DateCheckValue(
            kind="position",
            value=_position(day, summary),
            unit="label",
            source=risk_source,
            as_of=as_of,
        ),
        DateCheckValue(
            kind="cycle_days",
            value=crop.cycle_days,
            unit="days",
            source=crop_source,
            as_of=as_of,
        ),
    ]
    cycle_end = day + timedelta(days=crop.cycle_days)
    values.append(
        DateCheckValue(
            kind="cycle_end",
            value=_month_day(cycle_end, day.year),
            unit="month-day",
            source=crop_source,
            as_of=as_of,
        )
    )
    ends = {
        year: found
        for year, rain in rain_by_year.items()
        if (found := season_end(rain, year, end)) is not None
    }
    if not ends:
        return values
    median_end = nearest_rank([calendar_day(d) for d in ends.values()], 50)
    within = sum(
        date(year, day.month, day.day) + timedelta(days=crop.cycle_days) <= found
        for year, found in ends.items()
    )
    values += [
        DateCheckValue(
            kind="season_end",
            value=f"{median_end:%m-%d}",
            unit="month-day",
            source=end_source,
            as_of=as_of,
        ),
        DateCheckValue(
            kind="margin_days",
            value=(median_end - cycle_end).days,
            unit="days",
            source=end_source,
            as_of=as_of,
        ),
        DateCheckValue(
            kind="cycle_within_season",
            value=round(100 * within / len(ends), 1),
            unit="%",
            source=end_source,
            as_of=as_of,
            uncertainty=wilson_interval(within, len(ends)),
        ),
    ]
    return values


def _position(day: date, summary: OnsetSummary) -> str:
    window = f"{summary.start:%m-%d} to {summary.end:%m-%d}"
    if day < summary.start:
        return f"before the window ({window})"
    if day > summary.end:
        return f"after the window ({window})"
    return f"in the window ({window})"


def _month_day(day: date, year: int) -> str:
    text = f"{day:%m-%d}"
    return text if day.year == year else f"{text} of the next year"
