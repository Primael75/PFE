"""Sowing window of a commune and the dry-spell risk of each date (EF-09).

Domain code, no I/O. Every rule value comes from the zone profile
(`sowing_window` section): reference years, percentile, risk period and
the second onset method.

- Start: the earlier of the two methods' median onset over the reference
  years.
- End: the percentile of the profile (75th) of the first method's onsets,
  the date by which the season had started in 3 years out of 4.
- The window is never narrower than the gap between the two medians.
- Risk of a date: share of reference years in which the days from that date
  hold a dry run longer than the profile allows.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt

from agritech.core.tool_output import Interval, Source, SourcedValue
from agritech.sowing.onset import OnsetCriterion, yearly_onsets

# Window dates are calendar days; they are placed in a non-leap year to be
# compared and counted.
_CALENDAR_YEAR = 2001


class WindowSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    first_year: int
    last_year: int
    end_percentile: int = Field(ge=50, le=99)
    risk_days: PositiveInt
    max_dry_spell_days: int = Field(ge=0)
    min_years: PositiveInt
    second_onset: OnsetCriterion


class WindowValue(SourcedValue):
    """One value of the window: its start, its end, or the risk of one date."""

    role: Literal["start", "end", "risk"]
    day: str  # calendar day, "MM-DD"


class NotEnoughYears(ValueError):
    """Too few reference years with an onset to give a window."""


@dataclass(frozen=True)
class OnsetSummary:
    """What the window needs from the onsets of the reference years."""

    start: date  # in _CALENDAR_YEAR
    end: date
    gap_days: int
    years: int  # years with an onset, for the first method


def calendar_day(day: date) -> date:
    return date(_CALENDAR_YEAR, day.month, day.day)


def nearest_rank(days: Sequence[date], percent: int) -> date:
    """The day reached by `percent` % of the years: an observed day, not an average."""
    ordered = sorted(days)
    return ordered[math.ceil(percent / 100 * len(ordered)) - 1]


def onset_summary(
    rain_mm: Sequence[float | None],
    first_day: date,
    criterion: OnsetCriterion,
    settings: WindowSettings,
) -> OnsetSummary:
    """Medians of both methods and the end percentile, over whole reference years.

    Slow (xclim, about 2 s per method for 30 years): the server keeps it.
    """
    first = _onsets(rain_mm, first_day, criterion, settings)
    second = _onsets(rain_mm, first_day, settings.second_onset, settings)
    median_first, median_second = nearest_rank(first, 50), nearest_rank(second, 50)
    start = min(median_first, median_second)
    gap = abs((median_first - median_second).days)
    end = max(nearest_rank(first, settings.end_percentile), start + timedelta(gap))
    return OnsetSummary(start=start, end=end, gap_days=gap, years=len(first))


def dry_spell_risk(
    rain_by_year: Mapping[int, Sequence[float | None]],
    day: date,
    settings: WindowSettings,
    wet_day_mm: float,
) -> tuple[int, int]:
    """(years with a too long dry run from `day`, years counted).

    `rain_by_year` holds each year from 1 January. A missing day counts as
    dry, as in the onset criterion.
    """
    failures = 0
    for year, rain in rain_by_year.items():
        start = (date(year, day.month, day.day) - date(year, 1, 1)).days
        longest = current = 0
        for value in rain[start : start + settings.risk_days]:
            current = current + 1 if value is None or value < wet_day_mm else 0
            longest = max(longest, current)
        failures += longest > settings.max_dry_spell_days
    return failures, len(rain_by_year)


def window_values(
    summary: OnsetSummary,
    rain_by_year: Mapping[int, Sequence[float | None]],
    settings: WindowSettings,
    criterion: OnsetCriterion,
    rainfall: Source,
) -> list[WindowValue]:
    """Start, end, then the risk of every date of the window, as tool output."""
    source = Source(
        name=(
            f"{rainfall.name}, {settings.first_year}-{settings.last_year}; onset "
            f"criteria {criterion.name} and {settings.second_onset.name} "
            f"({settings.second_onset.reference}); risk: dry run of more than "
            f"{settings.max_dry_spell_days} days in the {settings.risk_days} days "
            "after sowing"
        ),
        url=rainfall.url,
    )
    as_of = date(settings.last_year, 12, 31)
    values = [
        WindowValue(
            role=role,
            day=f"{d:%m-%d}",
            value=f"{d:%m-%d}",
            unit="month-day",
            source=source,
            as_of=as_of,
        )
        for role, d in (("start", summary.start), ("end", summary.end))
    ]
    day = summary.start
    while day <= summary.end:
        failures, years = dry_spell_risk(
            rain_by_year, day, settings, criterion.wet_day_mm
        )
        values.append(
            WindowValue(
                role="risk",
                day=f"{day:%m-%d}",
                value=round(100 * failures / years, 1),
                unit="%",
                source=source,
                as_of=as_of,
                uncertainty=wilson_interval(failures, years),
            )
        )
        day += timedelta(days=1)
    return values


def wilson_interval(failures: int, years: int, z: float = 1.96) -> Interval:
    """95 % interval of a share counted on few years, in percent (Wilson score)."""
    p = failures / years
    centre = (p + z * z / (2 * years)) / (1 + z * z / years)
    half = z * math.sqrt(p * (1 - p) / years + z * z / (4 * years * years))
    half /= 1 + z * z / years
    return Interval(
        low=round(100 * max(0.0, centre - half), 1),
        high=round(100 * min(1.0, centre + half), 1),
    )


def split_years(
    rain_mm: Sequence[float | None], first_day: date
) -> dict[int, list[float | None]]:
    """A series of whole years, cut into one list per year from 1 January."""
    years: dict[int, list[float | None]] = {}
    for i, value in enumerate(rain_mm):
        years.setdefault((first_day + timedelta(days=i)).year, []).append(value)
    return years


def _onsets(
    rain_mm: Sequence[float | None],
    first_day: date,
    criterion: OnsetCriterion,
    settings: WindowSettings,
) -> list[date]:
    found = [
        calendar_day(day)
        for day in yearly_onsets(rain_mm, first_day, criterion).values()
        if day is not None
    ]
    if len(found) < settings.min_years:
        raise NotEnoughYears(
            f"{criterion.name}: {len(found)} years with an onset, "
            f"{settings.min_years} needed"
        )
    return found
