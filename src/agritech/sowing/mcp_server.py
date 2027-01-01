"""Sowing MCP server (case A of the template): onset date and sowing window.

Configuration, by environment variable:
- AGRITECH_CHIRPS_DIR: folder of the yearly CHIRPS GeoTIFFs (docs/data/chirps.md);
- AGRITECH_BOUNDARIES_DIR: folder of the commune polygons (geoBoundaries);
- AGRITECH_RAINFALL_CSV: daily rainfall per commune, written by
  scripts/chirps_by_commune.py (read once, for the sowing window);
- AGRITECH_SUITABILITY_DIR: folder of the maps of crop_suitability (soil
  pH, rainfall and temperature normals), prepared once by the scripts named
  in the profile;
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
from agritech.data.point_raster import read_point
from agritech.sowing import date_check, onset, suitability, window
from agritech.sowing.weather import ForecastError
from agritech.sowing.weather_mcp_server import commune_point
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


@mcp.tool(name="sowing_date_check")
def sowing_date_check(commune: str, day: str, crop: str) -> ToolResult:
    """Judge a sowing date proposed by the user, on past rainfall (1981-2010).

    `commune` is a commune of the zone, for example "Parakou"; `day` the
    proposed date, "MM-DD" or "YYYY-MM-DD" (the year is ignored), for example
    "05-20"; `crop` one of maize, sorghum, cowpea, cassava. Returns the
    historical false-start risk of that date (in %), whether it lies before,
    in or after the sowing window, the crop cycle in days, when the cycle
    ends, the usual end of the rains, the margin between the two, and the
    share of past years in which the cycle ended before the rains did. All
    historical, not a forecast of this year.
    """
    started = time.perf_counter()
    profile = _profile()
    name = profile.find_commune(commune)
    if name is None:
        return missing_data(f"{commune} is not a commune of zone {profile.id}.")
    cycle = profile.find_crop(crop)
    if cycle is None:
        known = ", ".join(c.id for c in profile.crops)
        return missing_data(f"{crop} is not a crop of zone {profile.id} ({known}).")
    if profile.season_end is None:
        return missing_data(f"Zone {profile.id} has no end-of-rains criterion.")
    try:
        proposed = _calendar_day(day)
    except ValueError:
        return missing_data(f"{day} is not a date: give MM-DD, for example 05-20.")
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
    values = date_check.date_check_values(
        proposed,
        cycle,
        summary,
        window.split_years(rain, first),
        settings,
        profile.onset_criterion.wet_day_mm,
        profile.season_end,
        profile.rainfall,
    )
    logger.info(
        "sowing_date_check %s %s %s in %.0f ms",
        name,
        f"{proposed:%m-%d}",
        cycle.id,
        (time.perf_counter() - started) * 1000,
    )
    return ToolResult(
        content=_describe_date_check(name, proposed, cycle.id, values),
        structured_content={"values": [v.model_dump(mode="json") for v in values]},
    )


def _calendar_day(text: str) -> date:
    parts = text.strip().split("-")
    if len(parts) == 3:
        parts = parts[1:]
    if len(parts) != 2:
        raise ValueError(text)
    # 2001: a year without 29 February, as the window's calendar days.
    return date(2001, int(parts[0]), int(parts[1]))


def _number(value: float | str) -> str:
    # Whole days are read back as floats by the common output: shown as days.
    return (
        str(int(value))
        if isinstance(value, float) and value.is_integer()
        else str(value)
    )


def _describe_date_check(
    name: str, day: date, crop: str, values: list[date_check.DateCheckValue]
) -> str:
    # The model reads this text: every figure with its nature and source (EF-04).
    by_kind = {v.kind: v for v in values}
    risk, cycle = by_kind["risk"], by_kind["cycle_days"]
    lines = [
        f"Sowing {crop} in {name} on {day:%m-%d} (historical, not a forecast):",
        (
            f"- false-start risk: {risk.value} % of past years (95 % range "
            f"{risk.uncertainty.low} to {risk.uncertainty.high} %); "
            f"source: {risk.source.name} ({risk.source.url})"
        ),
        f"- date {by_kind['position'].value}",
        (
            f"- crop cycle: {_number(cycle.value)} days, ending on "
            f"{by_kind['cycle_end'].value}; source: {cycle.source.name}"
        ),
    ]
    if "season_end" not in by_kind:
        lines.append("- end of the rains not found in the reference years")
        return "\n".join(lines)
    end, margin = by_kind["season_end"], by_kind["margin_days"]
    within = by_kind["cycle_within_season"]
    lines += [
        (
            f"- usual end of the rains (median): {end.value}; margin: "
            f"{_number(margin.value)} days (negative: the cycle ends after the rains)"
        ),
        (
            f"- cycle ended before the rains in {within.value} % of past years "
            f"(95 % range {within.uncertainty.low} to {within.uncertainty.high} %); "
            f"source: {end.source.name} ({end.source.url})"
        ),
    ]
    return "\n".join(lines)


@mcp.tool(name="crop_suitability")
def crop_suitability(
    commune: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
) -> ToolResult:
    """Suitability of maize, sorghum, cassava and cowpea at a place, from 0 to 1.

    Give a commune of the zone, for example "Parakou" (the centre of the
    commune is used), or a point (latitude and longitude). Returns the soil pH
    (iSDAsoil, 0-20 cm), the mean annual rainfall and the mean growing-season
    temperature of the place, then for each crop a score from 0 (outside what
    the crop tolerates) to 1 (optimal), the lowest of the three factor scores
    of the FAO EcoCrop model, and the limiting factor. A score is not a yield.
    """
    started = time.perf_counter()
    profile = _profile()
    settings = profile.crop_suitability
    if settings is None:
        return missing_data(f"Zone {profile.id} has no crop suitability data.")
    try:
        place, latitude, longitude = _place(commune, latitude, longitude)
    except ForecastError as error:
        return missing_data(str(error))
    folder = _data_dir("AGRITECH_SUITABILITY_DIR")
    absent = [
        layer.file
        for layer in (settings.soil_ph, settings.rainfall, settings.temperature)
        if not (folder / layer.file).exists()
    ]
    if absent:
        # A map not prepared yet is missing data, never a crash (ENF-03).
        return missing_data(
            f"Crop suitability maps not prepared in {folder}: {', '.join(absent)}."
        )
    ph, ph_sd = read_point(folder / settings.soil_ph.file, latitude, longitude, (1, 2))
    (rain,) = read_point(folder / settings.rainfall.file, latitude, longitude)
    (temperature,) = read_point(folder / settings.temperature.file, latitude, longitude)
    missing = [
        label
        for label, value in (
            ("soil pH", ph),
            ("rainfall", rain),
            ("temperature", temperature),
        )
        if value is None
    ]
    if missing:
        return missing_data(
            f"No {', '.join(missing)} at {place}: outside zone {profile.id}, "
            "or no prediction there (water, rock, town)."
        )
    conditions = suitability.Conditions(
        soil_ph=ph, soil_ph_sd=ph_sd or 0.0, rainfall_mm=rain, temperature_c=temperature
    )
    layers = {
        "soil_ph": suitability.Layer(settings.soil_ph.source, settings.soil_ph.as_of),
        "rainfall_mm": suitability.Layer(
            settings.rainfall.source, settings.rainfall.as_of
        ),
        "temperature_c": suitability.Layer(
            settings.temperature.source, settings.temperature.as_of
        ),
    }
    values = suitability.suitability_values(
        conditions, suitability.load_requirements(), layers
    )
    logger.info(
        "crop_suitability %s in %.0f ms",
        place,
        (time.perf_counter() - started) * 1000,
    )
    return ToolResult(
        content=_describe_suitability(place, values),
        structured_content={"values": [v.model_dump(mode="json") for v in values]},
    )


def _place(
    commune: str | None, latitude: float | None, longitude: float | None
) -> tuple[str, float, float]:
    if commune is not None:
        if latitude is not None or longitude is not None:
            raise ForecastError("Give a commune or a point, not both.")
        name, latitude, longitude = commune_point(commune)
        return (
            f"{name} (centre of the commune: {latitude}, {longitude})",
            latitude,
            longitude,
        )
    if latitude is None or longitude is None:
        raise ForecastError("Give a commune, or a latitude and a longitude.")
    return f"{latitude}, {longitude}", latitude, longitude


def _describe_suitability(
    place: str, values: list[suitability.SuitabilityValue]
) -> str:
    # The model reads this text: every figure with its source (EF-04).
    conditions = [v for v in values if v.kind != "score"]
    scores = [v for v in values if v.kind == "score"]
    lines = [f"Conditions at {place}:"]
    for v in conditions:
        text = f"- {v.kind}: {v.value} {v.unit}"
        if v.uncertainty is not None:
            text += f" (one standard deviation: {v.uncertainty.low} to {v.uncertainty.high})"
        lines.append(f"{text}; source: {v.source.name} ({v.source.url})")
    lines.append(
        "Crop suitability, from 0 (outside the crop's tolerance) to 1 (optimal); "
        "not a yield:"
    )
    for v in scores:
        limit = ", ".join(v.limiting) if v.limiting else "none"
        lines.append(
            f"- {v.crop}: {v.value} (range {v.uncertainty.low} to "
            f"{v.uncertainty.high} with the soil pH uncertainty), limiting "
            f"factor: {limit}; source: {v.source.name} ({v.source.url})"
        )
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
