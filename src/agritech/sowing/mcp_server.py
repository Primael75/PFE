"""Sowing MCP server (case A of the template): the season onset tool.

Configuration, by environment variable:
- AGRITECH_CHIRPS_DIR: folder of the yearly CHIRPS GeoTIFFs (docs/data/chirps.md);
- AGRITECH_BOUNDARIES_DIR: folder of the commune polygons (geoBoundaries);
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
from agritech.data.chirps import CommuneDay, read_communes, read_year
from agritech.sowing import onset
from agritech.sowing.zone_profile import DEFAULT_PROFILE, ZoneProfile, load_zone_profile

logger = logging.getLogger(__name__)

mcp = FastMCP(name="agritech-sowing")
mcp.add_middleware(ToolCallLogMiddleware())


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


def create_app():
    """Build the HTTP application served by uvicorn, as Fred will call it."""
    configure_logging()
    _warm_up()
    return mcp.http_app(path="/mcp", stateless_http=True, json_response=True)


def _warm_up() -> None:
    # At startup, not on the first farmer's question (ENF-01).
    started = time.perf_counter()
    onset.warm_up(_profile().onset_criterion)
    logger.info("xclim ready in %.1f s", time.perf_counter() - started)


if __name__ == "__main__":
    configure_logging()
    _warm_up()
    mcp.run()
