"""Markets MCP server (case A of the template): market prices and net price.

Configuration, by environment variable:
- AGRITECH_PRICES_DIR: folder of the WFP price files (docs/data/wfp-prices-benin.md).
The zone is a tool parameter: its profile is config/zones/<zone>.yaml, and the
file name, the departments and the product names come from it (EF-01).
"""

import functools
import logging
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import Annotated

import yaml
from fastmcp import FastMCP
from fastmcp.tools import ToolResult
from pydantic import Field, ValidationError

from agritech.core.logging_config import configure_logging
from agritech.core.tool_call_log import ToolCallLogMiddleware
from agritech.core.tool_output import Source, SourcedValue, missing_data
from agritech.markets.net_price import (
    Assumption,
    OptionResult,
    SellingCosts,
    price_assumption,
    price_change,
    sell_now,
    store,
    user_value,
)
from agritech.markets.net_price import describe as describe_net_price
from agritech.markets.net_price import other_market as other_market_option
from agritech.markets.prices import (
    DEFAULT_VARIETY,
    PriceError,
    PriceSettings,
    describe,
    find_market,
    matches,
    monthly_prices,
)
from agritech.markets.wfp import read_prices

logger = logging.getLogger(__name__)

mcp = FastMCP(name="agritech-markets")
mcp.add_middleware(ToolCallLogMiddleware())

ZONES_DIR = Path(__file__).resolve().parents[3] / "config" / "zones"
# A zone id is a file name stem, never a path ("../x").
ZONE_ID = re.compile(r"[a-z0-9-]+")


def _read_profile(zone: str) -> dict:
    path = ZONES_DIR / f"{zone}.yaml"
    if not ZONE_ID.fullmatch(zone) or not path.is_file():
        raise PriceError(f"Unknown zone {zone}.")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_price_settings(zone: str) -> PriceSettings:
    """Price part of a zone profile. Not sowing's reader: that one needs xclim."""
    raw = _read_profile(zone)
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


def load_selling_costs(zone: str) -> SellingCosts:
    """Selling costs part of a zone profile (docs/data/selling-costs.md)."""
    costs = _read_profile(zone).get("sources", {}).get("selling_costs")
    if costs is None:
        raise PriceError(f"Zone {zone} declares no selling costs in its profile.")
    try:
        return SellingCosts.model_validate({**costs, "zone": zone})
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in e['loc'])}: {e['msg']}"
            for e in error.errors()
        )
        raise PriceError(
            f"Selling costs of zone {zone} are invalid: {problems}"
        ) from error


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
    are ignored, and WFP's suffix in parentheses can be left out); `product`
    is a product of the zone profile, for example "maize"; `variety` picks
    another variety, for example "yellow" for maize (default: the profile's
    default variety). `start` and `end` (ISO dates) bound the series. Returns
    one price per month, oldest first, each dated and cited with its source.
    An unknown product or variety returns the list of known ones.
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


@mcp.tool(name="net_price")
def net_price(
    product: str,
    quantity_kg: Annotated[float, Field(gt=0)],
    market: str,
    zone: str = "zone-a",
    variety: str | None = None,
    store_months: Annotated[int, Field(ge=1)] | None = None,
    other_market: str | None = None,
    overrides: dict[str, float | list[float]] | None = None,
) -> ToolResult:
    """Net price, in XOF, of selling a quantity of a product: low and high.

    Always gives "sell_now" on `market`. Adds "store" when `store_months` is
    given (sell on the same market later; the future price comes from the
    price changes of past years) and "other_market" when `other_market` is
    given (another market of the zone, after transport and its losses).
    Every value used is listed with its source. `overrides` replaces any of
    them with the user's own, a number or a pair [low, high]: price,
    other_price, future_price, price_change, storage_loss, transport_loss,
    monthly_rate, bag_kg, bag_price, transport_per_kg; for example
    {"future_price": 360} or {"transport_per_kg": [30, 45]}.
    """
    started = time.perf_counter()
    try:
        options, structured = _net_price(
            product,
            quantity_kg,
            market,
            zone,
            variety,
            store_months,
            other_market,
            overrides or {},
        )
    except PriceError as error:
        logger.info(
            "net_price %s %s %s: %s (%.0f ms)",
            zone,
            market,
            product,
            error,
            (time.perf_counter() - started) * 1000,
        )
        return missing_data(str(error))
    logger.info(
        "net_price %s %s %s: %s in %.0f ms",
        zone,
        structured["market"],
        structured["commodity"],
        ", ".join(options),
        (time.perf_counter() - started) * 1000,
    )
    return ToolResult(
        content=describe_net_price(structured["product"], quantity_kg, options),
        structured_content=structured,
    )


def _net_price(
    product: str,
    quantity_kg: float,
    market: str,
    zone: str,
    variety: str | None,
    store_months: int | None,
    other_market: str | None,
    overrides: dict[str, float | list[float]],
) -> tuple[dict[str, OptionResult], dict]:
    today = date.today()
    given = {name: user_value(name, value, today) for name, value in overrides.items()}
    settings = load_price_settings(zone)
    commodity = settings.commodity(product, variety)

    # The price file and the selling costs are read only for what the user
    # has not given (a missing cost must not block an option that needs none).
    @functools.cache
    def rows() -> list:
        path = _prices_dir() / settings.file
        if not path.is_file():
            raise PriceError(f"No price file {settings.file} for zone {zone}.")
        return list(read_prices(path))

    @functools.cache
    def prices_at(name: str) -> tuple[str, list[SourcedValue]]:
        found = find_market(rows(), name, settings.departments)
        return found, monthly_prices(rows(), found, commodity, settings.source)

    @functools.cache
    def costs() -> SellingCosts:
        return load_selling_costs(zone)

    def cost(name: str) -> Assumption:
        return given.get(name) or costs().cost(name, product)

    if "price" in given:
        market_name, price = market.strip(), given["price"]
    else:
        market_name, here = prices_at(market)
        price = price_assumption("price", here[-1])
    options = {"sell_now": sell_now(quantity_kg, price)}
    extra: dict[str, dict] = {"sell_now": {}}

    if store_months is not None:
        change, future = given.get("price_change"), given.get("future_price")
        if change and future:
            raise PriceError("Give future_price or price_change, not both.")
        if change is None and future is None:
            _, history = prices_at(market)
            change = price_change(
                history, price.as_of.month, store_months, costs().min_years_for_change
            ).assumption(store_months, settings.source, history[-1].as_of)
        if "bag_kg" in given and "bag_price" in given:
            bag_kg, bag_price = given["bag_kg"], given["bag_price"]
        else:
            bag_kg, bag_price = costs().bag_size_and_price(product)
            bag_kg = given.get("bag_kg", bag_kg)
            bag_price = given.get("bag_price", bag_price)
        options["store"] = store(
            quantity_kg,
            store_months,
            price,
            cost("storage_loss"),
            cost("monthly_rate"),
            bag_kg,
            bag_price,
            change=change,
            future_price=future,
        )
        extra["store"] = {"months": store_months}

    if other_market is not None:
        if "other_price" in given:
            other_name, other_price = other_market.strip(), given["other_price"]
        else:
            other_name, there = prices_at(other_market)
            other_price = price_assumption("other_price", there[-1])
        # A name given with its own price is not looked up: it may lack the suffix.
        if matches(other_name, market_name) or matches(market_name, other_name):
            raise PriceError("other_market must be another market than market.")
        options["other_market"] = other_market_option(
            quantity_kg, other_price, cost("transport_loss"), cost("transport_per_kg")
        )
        extra["other_market"] = {"market": other_name}

    structured = {
        "zone": zone,
        "market": market_name,
        "product": product.strip().casefold(),
        "variety": (variety or DEFAULT_VARIETY).strip().casefold(),
        "commodity": commodity,
        "quantity_kg": quantity_kg,
        "options": {
            name: {**extra[name], **result.model_dump(mode="json")}
            for name, result in options.items()
        },
    }
    return options, structured


def create_app():
    """Build the HTTP application served by uvicorn, as Fred will call it."""
    configure_logging()
    return mcp.http_app(path="/mcp", stateless_http=True, json_response=True)


if __name__ == "__main__":
    configure_logging()
    mcp.run()
