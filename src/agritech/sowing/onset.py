"""Rainy season onset: the first day from which sowing is not a false start.

Domain code, no I/O. Every threshold comes from an `OnsetCriterion`, read
from the zone profile: another zone or another published rule changes the
profile, not this code (H-T1, CA-02). The rule itself is computed by xclim
(`rain_season`), the reference library for climate indices.
"""

import math
from collections.abc import Sequence
from datetime import date, timedelta
from enum import StrEnum

import numpy as np
import pandas as pd
import xarray as xr
import xclim
from pydantic import BaseModel, ConfigDict, Field, NonNegativeFloat, PositiveInt
from xclim.indicators.atmos import rain_season

from agritech.core.tool_output import Source, SourcedValue

NO_ONSET = "no onset this year"


class OnsetDay(StrEnum):
    """Which day of the wet window is reported as the onset."""

    # First day of the window: the first useful rain, the farmer's date.
    FIRST_DAY_OF_WINDOW = "first_day_of_window"
    # Last day of the window, when the cumulative rain reaches the threshold.
    THRESHOLD_DAY = "threshold_day"


class MonthDay(BaseModel):
    model_config = ConfigDict(frozen=True)

    month: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=31)

    def in_year(self, year: int) -> date:
        return date(year, self.month, self.day)


class OnsetCriterion(BaseModel):
    """Onset rule of the Sivakumar (1988) family, with all its parameters.

    A day starts the season when the rain of `window_days` consecutive days
    from it reaches `window_threshold_mm`, and no dry spell longer than
    `max_dry_spell_days` occurs in the `check_days` days after that window.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    reference: str
    search_from: MonthDay
    search_to: MonthDay
    window_days: PositiveInt
    window_threshold_mm: NonNegativeFloat
    check_days: PositiveInt
    max_dry_spell_days: int = Field(ge=0)
    wet_day_mm: NonNegativeFloat
    onset_day: OnsetDay


class IncompleteSeries(ValueError):
    """The series stops before the onset of its year can be decided."""


def season_onset(
    rain_mm: Sequence[float | None], first_day: date, criterion: OnsetCriterion
) -> date | None:
    """Onset date in the year of `first_day`, or None when the year has none.

    `rain_mm` holds one daily value per day from `first_day`, within one
    calendar year. A missing day (None or NaN) adds nothing to a window and
    counts as dry: both choices can only delay the onset, never advance it on
    rain that was not observed. A negative value is impossible and must be
    cleaned upstream.
    """
    _check_values(rain_mm)
    year = first_day.year
    if first_day > criterion.search_from.in_year(year):
        raise ValueError(
            f"series starts on {first_day}, after the search start "
            f"{criterion.search_from.in_year(year)}"
        )
    last_day = first_day + timedelta(days=len(rain_mm) - 1)
    if last_day.year != year:
        raise ValueError(f"series spans more than the year {year}")

    # The year is padded with dry days to 31 December: xclim fails on a
    # series that stops inside its search window, and any onset whose check
    # period falls on this padding is rejected below.
    days = (date(year, 12, 31) - first_day).days + 1
    values = np.zeros(days)
    values[: len(rain_mm)] = [_rain(v) for v in rain_mm]
    found = _xclim_threshold_days(values, first_day, criterion)[0]
    if found is not None and found + timedelta(days=criterion.check_days) > last_day:
        # Accepted only on padding days: the check period is not observed yet.
        raise IncompleteSeries(
            f"rainfall ends on {last_day}, during the check of {found}"
        )
    if found is None:
        # "No onset" only when every candidate could be judged in full.
        decided = criterion.search_to.in_year(year) + timedelta(
            days=criterion.window_days - 1 + criterion.check_days
        )
        if last_day < decided:
            raise IncompleteSeries(
                f"rainfall ends on {last_day}, needed until {decided}"
            )
        return None
    return _reported_day(found, criterion)


def yearly_onsets(
    rain_mm: Sequence[float | None], first_day: date, criterion: OnsetCriterion
) -> dict[int, date | None]:
    """Onset of every year of a series of whole calendar years, in one xclim call.

    Same rule as `season_onset`, about thirty times faster than one call per
    year: the sowing window needs 30 years per answer (ENF-01). Missing days
    are handled as in `season_onset`.
    """
    _check_values(rain_mm)
    last_day = first_day + timedelta(days=len(rain_mm) - 1)
    if (first_day.month, first_day.day) != (1, 1) or (
        last_day.month,
        last_day.day,
    ) != (12, 31):
        raise ValueError(
            f"whole calendar years expected, not {first_day} to {last_day}"
        )
    values = np.array([_rain(v) for v in rain_mm], dtype=float)
    found = _xclim_threshold_days(values, first_day, criterion)
    years = range(first_day.year, last_day.year + 1)
    return {
        year: None if day is None else _reported_day(day, criterion)
        for year, day in zip(years, found, strict=True)
    }


def _reported_day(threshold_day: date, criterion: OnsetCriterion) -> date:
    if criterion.onset_day is OnsetDay.FIRST_DAY_OF_WINDOW:
        return threshold_day - timedelta(days=criterion.window_days - 1)
    return threshold_day


def onset_date(
    rain_mm: Sequence[float | None],
    first_day: date,
    criterion: OnsetCriterion,
    rainfall: Source,
) -> SourcedValue:
    """The onset as the common tool output: an ISO date, or an explicit "no onset"."""
    onset = season_onset(rain_mm, first_day, criterion)
    source = Source(
        name=f"{rainfall.name}; onset criterion {criterion.name} ({criterion.reference})",
        url=rainfall.url,
    )
    as_of = first_day + timedelta(days=len(rain_mm) - 1)
    if onset is None:
        return SourcedValue(value=NO_ONSET, unit="label", source=source, as_of=as_of)
    return SourcedValue(
        value=onset.isoformat(), unit="date", source=source, as_of=as_of
    )


def warm_up(criterion: OnsetCriterion) -> None:
    """Run one computation, so that numba compiles before the first real call.

    The first xclim call takes about 4 s, over the 3 s of ENF-01.
    """
    season_onset([0.0] * 365, date(2001, 1, 1), criterion)


def xclim_parameters(criterion: OnsetCriterion) -> dict:
    """The profile criterion in xclim's terms."""
    return {
        "thresh_wet_start": f"{criterion.window_threshold_mm} mm",
        "window_wet_start": criterion.window_days,
        "window_not_dry_start": criterion.check_days,
        "thresh_dry_start": f"{criterion.wet_day_mm} mm",
        # xclim rejects a dry sequence of window_dry_start days; the profile
        # tolerates max_dry_spell_days, so the first rejected length is one more.
        "window_dry_start": criterion.max_dry_spell_days + 1,
        "method_dry_start": "per_day",
        "date_min_start": f"{criterion.search_from.month:02d}-{criterion.search_from.day:02d}",
        "date_max_start": f"{criterion.search_to.month:02d}-{criterion.search_to.day:02d}",
    }


def _xclim_threshold_days(
    values: np.ndarray, first_day: date, criterion: OnsetCriterion
) -> list[date | None]:
    """Day each year's window reaches the threshold, as xclim finds it."""
    pr = xr.DataArray(
        values,
        dims="time",
        coords={"time": pd.date_range(first_day, periods=len(values), freq="D")},
        attrs={"units": "mm/d", "standard_name": "precipitation_flux"},
    )
    # Missing days are already 0 mm; xclim's own check would drop a year
    # with any gap.
    with xclim.set_options(
        check_missing="skip", data_validation="log", cf_compliance="log"
    ):
        result = rain_season(pr, **xclim_parameters(criterion), freq="YS")
    start = result[next(iter(result.data_vars))]
    found = []
    for year, day_of_year in zip(
        start["time"].dt.year.values, start.values, strict=True
    ):
        if math.isnan(float(day_of_year)):
            found.append(None)
        else:
            # xclim returns the day of the year when the window reaches the threshold.
            found.append(date(int(year), 1, 1) + timedelta(days=int(day_of_year) - 1))
    return found


def _check_values(rain_mm: Sequence[float | None]) -> None:
    for i, value in enumerate(rain_mm):
        if value is not None and value < 0:
            raise ValueError(f"impossible rain value {value} mm at index {i}")


def _rain(value: float | None) -> float:
    return 0.0 if value is None or math.isnan(value) else value
