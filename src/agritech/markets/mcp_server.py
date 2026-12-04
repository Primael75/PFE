"""Markets MCP server (case A of the template): the market prices tool.

Configuration, by environment variable:
- AGRITECH_PRICES_DIR: folder of the WFP price files (docs/data/wfp-prices-benin.md).
The zone is a tool parameter: its profile is config/zones/<zone>.yaml, and the
file name, the departments and the product names come from it (EF-01).
"""

import logging
import os
import re
import time
from datetime import date
from pathlib import Path

import yaml
from fastmcp import FastMCP
from fastmcp.tools import ToolResult

from agritech.core.logging_config import configure_logging
from agritech.core.tool_call_log import ToolCallLogMiddleware
from agritech.core.tool_output import Source, missing_data
from agritech.markets.prices import (
    DEFAULT_VARIETY,
    PriceError,
    PriceSettings,
    describe,
    find_market,
    monthly_prices,
)
from agritech.markets.wfp import read_prices

logger = logging.getLogger(__name__)

mcp = FastMCP(name="agritech-markets")
mcp.add_middleware(ToolCallLogMiddleware())

ZONES_DIR = Path(__file__).resolve().parents[3] / "config" / "zones"
# A zone id is a file name stem, never a path ("../x").
ZONE_ID = re.compile(r"[a-z0-9-]+")


def load_price_settings(zone: str) -> PriceSettings:
    """Price part of a zone profile. Not sowing's reader: that one needs xclim."""
    path = ZONES_DIR / f"{zone}.yaml"
    if not ZONE_ID.fullmatch(zone) or not path.is_file():
        raise PriceError(f"Unknown zone {zone}.")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    prices = raw.get("sources", {}).get("prices")
    if prices is None:
        raise PriceError(f"Zone {zone} declares no price source in its profile.")
    return PriceSettings(
        zone=zone,
        departments=frozenset(raw.get("communes", {})),
        source=Source(name=prices["name"], url=prices.get("url")),
        file=prices["file"],
        products=prices.get("products", {}),
    )


def _prices_dir() -> Path:
    if not os.environ.get("AGRITECH_PRICES_DIR"):
        raise RuntimeError("Set AGRITECH_PRICES_DIR")
    return Path(os.environ["AGRITECH_PRICES_DIR"])


@mcp.tool(name="market_prices")
def market_prices(
    market: str,
    product: str,
    zone: str = "zone-a",
    variety: str | None = None,
    start: date | None = None,
    end: date | None = None,
) -> ToolResult:
    """Monthly retail prices of a product on a market, in XOF/kg, from WFP.

    `market` is a market of the zone, for example "Parakou" (case and accents
    are ignored); `product` is a product of the zone profile, for example
    "maize"; `variety` picks another variety, for example "yellow" for maize
    (default: the profile's default variety). `start` and `end` (ISO dates)
    bound the series. Returns one price per month, oldest first, each dated
    and cited with its source. An unknown product or variety returns the list
    of known ones.
    """
    started = time.perf_counter()
    try:
        # Read on every call: a changed profile or file applies without a restart.
        settings = load_price_settings(zone)
        commodity = settings.commodity(product, variety)
        path = _prices_dir() / settings.file
        if not path.is_file():
            raise PriceError(f"No price file {settings.file} for zone {zone}.")
        rows = list(read_prices(path))
        name = find_market(rows, market, settings.departments)
        series = monthly_prices(rows, name, commodity, settings.source, start, end)
    except PriceError as error:
        logger.info(
            "market_prices %s %s %s: %s (%.0f ms)",
            zone,
            market,
            product,
            error,
            (time.perf_counter() - started) * 1000,
        )
        return missing_data(str(error))
    logger.info(
        "market_prices %s %s %s: %d months to %s in %.0f ms",
        zone,
        name,
        commodity,
        len(series),
        series[-1].as_of,
        (time.perf_counter() - started) * 1000,
    )
    return ToolResult(
        content=describe(name, commodity, series),
        structured_content={
            "market": name,
            "product": product.strip().casefold(),
            "variety": (variety or DEFAULT_VARIETY).strip().casefold(),
            "commodity": commodity,
            "series": [value.model_dump(mode="json") for value in series],
        },
    )


def create_app():
    """Build the HTTP application served by uvicorn, as Fred will call it."""
    configure_logging()
    return mcp.http_app(path="/mcp", stateless_http=True, json_response=True)


if __name__ == "__main__":
    configure_logging()
    mcp.run()
