"""MCP server of the weather forecast tool (EF-14), case A of the template.

The point is either given (latitude, longitude) or taken from a commune of the
zone profile: the centre of its polygon in the geoBoundaries file that
onset_date uses. Configuration for communes, by environment variable:
- AGRITECH_BOUNDARIES_DIR: folder of the commune polygons (geoBoundaries);
- AGRITECH_ZONE_PROFILE: zone profile (default: config/zones/zone-a.yaml).
"""

import json
import logging
import os
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.tools import ToolResult

from agritech.core.logging_config import configure_logging
from agritech.core.tool_call_log import ToolCallLogMiddleware
from agritech.core.tool_output import missing_data
from agritech.sowing.weather import (
    MAX_DAYS,
    ForecastError,
    ForecastValue,
    OpenMeteoClient,
    centroid,
)

logger = logging.getLogger(__name__)

mcp = FastMCP(name="agritech-weather")
mcp.add_middleware(ToolCallLogMiddleware())
client: OpenMeteoClient | None = None  # created on first use, replaced in tests


def _get_client() -> OpenMeteoClient:
    global client
    if client is None:
        client = OpenMeteoClient()
    return client


def _describe(values: list[ForecastValue]) -> str:
    # The model reads this text: one line per day, with the source (EF-04).
    by_day: dict[str, dict[str, float]] = {}
    for item in values:
        by_day.setdefault(item.as_of.isoformat(), {})[item.variable] = item.value
    lines = [
        f"{day}: rain {v['precipitation_sum']} mm, "
        f"min {v['temperature_2m_min']} °C, max {v['temperature_2m_max']} °C"
        for day, v in by_day.items()
    ]
    source = values[0].source
    lines.append(
        f"Source: {source.name} ({source.url}). Weather data by Open-Meteo.com."
    )
    return "\n".join(lines)


def commune_point(commune: str) -> tuple[str, float, float]:
    """Name as spelled in the zone profile, and the centre of its polygon."""
    # Imported here: the profile module needs the rainfall dependencies, which
    # a point given by its coordinates does not.
    from agritech.sowing.zone_profile import DEFAULT_PROFILE, load_zone_profile

    profile = load_zone_profile(
        Path(os.environ.get("AGRITECH_ZONE_PROFILE", DEFAULT_PROFILE))
    )
    name = profile.find_commune(commune)
    if name is None:
        raise ForecastError(f"{commune} is not a commune of zone {profile.id}.")
    folder = os.environ.get("AGRITECH_BOUNDARIES_DIR")
    if not folder:
        raise ForecastError("Set AGRITECH_BOUNDARIES_DIR to use a commune.")
    path = Path(folder) / profile.boundaries_file
    if not path.exists():
        raise ForecastError(f"No commune polygons in {path}.")
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    geometry = next(
        (f["geometry"] for f in features if f["properties"].get("shapeName") == name),
        None,
    )
    if geometry is None:
        raise ForecastError(f"No polygon for {name} in {profile.boundaries_file}.")
    return (name, *centroid(geometry))


@mcp.tool(name="weather_forecast")
def weather_forecast(
    commune: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    days: int = MAX_DAYS,
) -> ToolResult:
    """Daily rain (mm) and minimum and maximum temperature (°C) forecast, for 1 to
    14 days, from Open-Meteo. Give either a commune of the zone, for example
    "Kandi", or a point (latitude and longitude). Use it to adjust sowing or crop
    advice to the coming days. Each value is dated with its forecast day."""
    try:
        if commune is not None:
            if latitude is not None or longitude is not None:
                raise ForecastError("Give a commune or a point, not both.")
            place, latitude, longitude = commune_point(commune)
            place = f"{place} (centre of the commune: {latitude}, {longitude})"
        elif latitude is None or longitude is None:
            raise ForecastError("Give a commune, or a latitude and a longitude.")
        else:
            place = f"{latitude}, {longitude}"
        values = _get_client().forecast(latitude, longitude, days)
    except ForecastError as error:
        logger.warning(
            "weather_forecast %s: %s", commune or (latitude, longitude), error
        )
        return missing_data(str(error))
    return ToolResult(
        content=f"Forecast for {place}\n" + _describe(values),
        structured_content={
            "values": [item.model_dump(mode="json") for item in values]
        },
    )


def create_app():
    """Build the HTTP application served by uvicorn, as Fred will call it."""
    configure_logging()
    return mcp.http_app(path="/mcp", stateless_http=True, json_response=True)


if __name__ == "__main__":
    configure_logging()
    mcp.run()
