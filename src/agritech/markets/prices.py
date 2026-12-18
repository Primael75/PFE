"""Monthly retail prices of a product on a market, from WFP price rows.

Domain code, no I/O: the rows and the zone settings are read by the MCP
server. Every place-dependent name (departments, WFP commodity names, price
source) comes from the zone profile, never from this code (EF-01, H-G).
"""

import re
import unicodedata
from collections.abc import Iterable, Sequence
from datetime import date

from pydantic import BaseModel, ConfigDict

from agritech.core.tool_output import Source, SourcedValue
from agritech.markets.wfp import PriceRow

UNIT = "XOF/kg"
DEFAULT_VARIETY = "default"

# (WFP unit, WFP currency) already in XOF/kg: the value is kept as is. Only
# cases seen in a real file are listed; any other one is an explicit error,
# never a guessed conversion factor.
HARMONISED = {("KG", "XOF")}

# WFP adds a note to some market names: "Malanville (CBM)".
MARKET_SUFFIX = re.compile(r"\s*\([^()]*\)\s*$")


class PriceError(Exception):
    """Missing or unusable price data, reported to the user as is (ENF-03)."""


class PriceSettings(BaseModel):
    """The price part of a zone profile."""

    model_config = ConfigDict(frozen=True)

    zone: str
    departments: frozenset[str]
    source: Source
    file: str
    # Product id -> variety -> WFP commodity name in this zone's file.
    products: dict[str, dict[str, str]]

    def commodity(self, product: str, variety: str | None = None) -> str:
        """WFP commodity name of a product variety, as declared in the profile."""
        varieties = self.products.get(product.strip().casefold())
        if varieties is None:
            known = ", ".join(sorted(self.products))
            raise PriceError(
                f"{product} is not a product of zone {self.zone} (products: {known})."
            )
        wanted = (variety or DEFAULT_VARIETY).strip().casefold()
        if wanted not in varieties:
            known = ", ".join(sorted(varieties))
            raise PriceError(
                f"No variety {wanted} for {product} in zone {self.zone} "
                f"(varieties: {known})."
            )
        return varieties[wanted]


def normalise(name: str) -> str:
    """Market name without case, surrounding spaces or accents ("Kerou" = "Kérou")."""
    decomposed = unicodedata.normalize("NFKD", name.strip())
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def matches(name: str, market: str) -> bool:
    """Whether a name is this market's, with or without its suffix in parentheses."""
    without_suffix = MARKET_SUFFIX.sub("", market)
    return normalise(name) in (normalise(market), normalise(without_suffix))


def find_market(
    rows: Iterable[PriceRow], name: str, departments: frozenset[str]
) -> str:
    """Market as spelled in the file, if it lies in one of the zone departments.

    The full name wins over a name without its suffix, so that every market
    stays reachable. Several markets for one name is an error, never a choice.
    """
    wanted = normalise(name)
    markets = {(r.market, r.department) for r in rows}
    found = {m for m in markets if normalise(m[0]) == wanted}
    if not found:
        found = {m for m in markets if matches(name, m[0])}
    if not found:
        raise PriceError(f"{name} is not a market of the price file.")
    inside = sorted(
        {market for market, department in found if department in departments}
    )
    if not inside:
        raise PriceError(f"{name} is not a market of the zone.")
    if len(inside) > 1:
        raise PriceError(
            f"{name} matches several markets of the zone: {', '.join(inside)}."
        )
    return inside[0]


def monthly_prices(
    rows: Iterable[PriceRow],
    market: str,
    commodity: str,
    source: Source,
    start: date | None = None,
    end: date | None = None,
) -> list[SourcedValue]:
    """Retail price series of one commodity on one market, oldest first, in XOF/kg."""
    series = sorted(
        (
            r
            for r in rows
            if r.market == market
            and r.commodity == commodity
            and r.price_type == "Retail"
        ),
        key=lambda r: r.day,
    )
    if not series:
        raise PriceError(f"No retail price of {commodity} at {market}.")
    kept = [
        r
        for r in series
        if (start is None or r.day >= start) and (end is None or r.day <= end)
    ]
    if not kept:
        raise PriceError(
            f"No price of {commodity} at {market} between {start or 'the start'} "
            f"and {end or 'the end'} (data from {series[0].day} to {series[-1].day})."
        )
    return [_sourced(r, source) for r in kept]


def _sourced(row: PriceRow, source: Source) -> SourcedValue:
    if (row.unit, row.currency) not in HARMONISED:
        raise PriceError(
            f"Price of {row.commodity} at {row.market} on {row.day} is in "
            f"{row.currency} per {row.unit}, which is not converted to {UNIT}."
        )
    return SourcedValue(value=row.price, unit=UNIT, source=source, as_of=row.day)


def describe(market: str, commodity: str, series: Sequence[SourcedValue]) -> str:
    """Text read by the model: the source once, then one line per month."""
    source = series[0].source
    head = f"Retail price of {commodity} at {market}, {len(series)} months, source: {source.name}"
    if source.url:
        head += f" ({source.url})"
    return "\n".join(
        [head] + [f"{v.as_of.isoformat()}: {v.value} {v.unit}" for v in series]
    )
