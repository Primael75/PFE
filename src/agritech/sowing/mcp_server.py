"""Sowing MCP server (case A of the template): onset date and sowing window.

Configuration, by environment variable:
- AGRITECH_CHIRPS_DIR: folder of the yearly CHIRPS GeoTIFFs (docs/data/chirps.md);
- AGRITECH_BOUNDARIES_DIR: folder of the commune polygons (geoBoundaries);
- AGRITECH_RAINFALL_CSV: daily rainfall per commune, written by
  scripts/chirps_by_commune.py (read once, for the sowing window);
- AGRITECH_ZONE_PROFILE: zone profile (default: config/zones/zone-a.yaml).
File names come from the profile, never from the code (EF-01).
"""

import logging
import os
import time
from datetime import date
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.tools import ToolResult

from agritech.core.logging_config import configure_logging
from agritech.core.tool_call_log import ToolCallLogMiddleware
from agritech.core.tool_output import missing_data, to_tool_result
from agritech.data.chirps import (
    CommuneDay,
    DailySeries,
    read_communes,
    read_rainfall_csv,
    read_year,
)
from agritech.sowing import onset, window
from agritech.sowing.zone_profile import DEFAULT_PROFILE, ZoneProfile, load_zone_profile

logger = logging.getLogger(__name__)

mcp = FastMCP(name="agritech-sowing")
mcp.add_middleware(ToolCallLogMiddleware())

# Filled on first use or at start-up, replaced by the tests.
rainfall: dict[str, DailySeries] | None = None
# Onset summaries are slow (xclim, about 4 s per commune): kept per commune
# and per profile values, so that a changed profile is computed again (CA-02).
_summaries: dict[tuple, window.OnsetSummary] = {}


def _profile() -> ZoneProfile:
    # Read on every call: a changed profile applies without a restart (CA-02).
    return load_zone_profile(
        Path(os.environ.get("AGRITECH_ZONE_PROFILE", DEFAULT_PROFILE))
    )


def _data_dir(variable: str) -> Path:
    if not os.environ.get(variable):
        raise RuntimeError(f"Set {variable}")
    return Path(os.environ[variable])


def daily_series(days: list[CommuneDay], year: int) -> list[float | None]:
    """One value per day from 1 January to the last day in the file.

    Placed by date, not by order: a band absent from the file becomes a
    missing day instead of shifting every later date.
    """
    first = date(year, 1, 1)
    last = max(d.day for d in days)
    series: list[float | None] = [None] * ((last - first).days + 1)
    for d in days:
        series[(d.day - first).days] = d.rain_mm
    return series


@mcp.tool(name="onset_date")
def onset_date(commune: str, year: int) -> ToolResult:
    """Rainy season onset date of a commune for a year since 1981.

    `commune` is a commune of the zone profile, for example "Kandi"; `year`
    is a past year, for example 1999. Returns an ISO date (the first day of
    the rains that start the season, Sivakumar criterion by default) or
    "no onset this year". Computed from CHIRPS daily rainfall averaged over
    the commune; the source and the criterion are given with the result.
    """
    started = time.perf_counter()
    profile = _profile()
    name = profile.find_commune(commune)
    if name is None:
        return missing_data(f"{commune} is not a commune of zone {profile.id}.")
    path = _data_dir("AGRITECH_CHIRPS_DIR") / profile.rainfall_file(year)
    if not path.exists():
        return missing_data(f"No CHIRPS rainfall for {year}.")
    boundaries = _data_dir("AGRITECH_BOUNDARIES_DIR") / profile.boundaries_file
    try:
        days, _ = read_year(path, year, read_communes(boundaries, [name]))
    except KeyError:
        return missing_data(f"No polygon for {name} in {profile.boundaries_file}.")
    try:
        result = onset.onset_date(
            daily_series(days, year),
            date(year, 1, 1),
            profile.onset_criterion,
            profile.rainfall,
        )
    except onset.IncompleteSeries as error:
        return missing_data(f"Rainfall of {year} is incomplete for {name}: {error}.")
    logger.info(
        "onset_date %s %d: %s in %.0f ms",
        name,
        year,
        result.value,
        (time.perf_counter() - started) * 1000,
    )
    return to_tool_result(result)


@mcp.tool(name="sowing_window")
def sowing_window(commune: str) -> ToolResult:
    """Advised sowing window of a commune, and the dry-spell risk of each date.

    `commune` is a commune of the zone profile, for example "Parakou". Returns
    the start and end of the window (calendar days, "MM-DD") and, for every
    date of it, the historical share of years (in %) with a dry spell of more
    than 7 days in the 30 days after sowing. The risk is historical
    (1981-2010), not a forecast of this year.
    """
    started = time.perf_counter()
    profile = _profile()
    name = profile.find_commune(commune)
    if name is None:
        return missing_data(f"{commune} is not a commune of zone {profile.id}.")
    series = _rainfall().get(name)
    settings = profile.sowing_window
    first, last = date(settings.first_year, 1, 1), date(settings.last_year, 12, 31)
    if series is None or series.first_day > first or series.last_day < last:
        return missing_data(
            f"No daily rainfall for {name} over {first.year}-{last.year}."
        )
    rain = series.between(first, last)
    try:
        summary = _summary(profile, name, rain, first)
    except window.NotEnoughYears as error:
        return missing_data(f"No sowing window for {name}: {error}.")
    values = window.window_values(
        summary,
        window.split_years(rain, first),
        settings,
        profile.onset_criterion,
        profile.rainfall,
    )
    logger.info(
        "sowing_window %s: %s to %s in %.0f ms",
        name,
        values[0].value,
        values[1].value,
        (time.perf_counter() - started) * 1000,
    )
    return ToolResult(
        content=_describe(name, values),
        structured_content={"values": [v.model_dump(mode="json") for v in values]},
    )


def _rainfall() -> dict[str, DailySeries]:
    global rainfall
    if rainfall is None:
        rainfall = read_rainfall_csv(_data_file("AGRITECH_RAINFALL_CSV"))
    return rainfall


def _data_file(variable: str) -> Path:
    if not os.environ.get(variable):
        raise RuntimeError(f"Set {variable}")
    return Path(os.environ[variable])


def _summary(
    profile: ZoneProfile, name: str, rain: list[float | None], first: date
) -> window.OnsetSummary:
    key = (name, profile.onset_criterion, profile.sowing_window)
    if key not in _summaries:
        _summaries[key] = window.onset_summary(
            rain, first, profile.onset_criterion, profile.sowing_window
        )
    return _summaries[key]


def _describe(name: str, values: list[window.WindowValue]) -> str:
    # The model reads this text: dates, risks, their nature and the source (EF-04).
    start, end, risks = values[0], values[1], values[2:]
    lines = [f"Sowing window for {name}: {start.value} to {end.value} (calendar days)."]
    lines.append(
        "Historical risk of a dry spell after sowing, per date "
        "(share of past years, with its 95 % range; not a forecast):"
    )
    lines += [
        f"{r.day}: {r.value} % ({r.uncertainty.low} to {r.uncertainty.high} %)"
        for r in risks
    ]
    lines.append(f"Source: {start.source.name} ({start.source.url}).")
    return "\n".join(lines)


def create_app():
    """Build the HTTP application served by uvicorn, as Fred will call it."""
    configure_logging()
    _warm_up()
    _preload_windows()
    return mcp.http_app(path="/mcp", stateless_http=True, json_response=True)


def _warm_up() -> None:
    # At startup, not on the first farmer's question (ENF-01).
    started = time.perf_counter()
    onset.warm_up(_profile().onset_criterion)
    logger.info("xclim ready in %.1f s", time.perf_counter() - started)


def _preload_windows() -> None:
    # Every commune of the profile, before the first question (ENF-01).
    started = time.perf_counter()
    for name in _profile().communes:
        sowing_window(name)
    logger.info("sowing windows ready in %.0f s", time.perf_counter() - started)


if __name__ == "__main__":
    configure_logging()
    _warm_up()
    _preload_windows()
    mcp.run()
