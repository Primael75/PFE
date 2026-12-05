"""Net price of three selling options for a quantity of a product (EF-21).

Domain code, no I/O: the zone's selling costs and the prices are read by the
MCP server. Every cost, rate, loss and price comes from the zone profile or
from the user, never from this code (EF-01, H-G). The formulas are those of
docs/data/selling-costs.md, section "How the net price is computed".
"""

import math
from collections.abc import Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from agritech.core.tool_output import Source, SourcedValue
from agritech.markets.prices import PriceError

CURRENCY = "XOF"
ALL_PRODUCTS = "all"
USER = "value given by the user"
COMPUTED = Source(
    name="Computed by net_price from the assumptions listed "
    "(docs/data/selling-costs.md)"
)

# Unit of every value the computation uses; the keys are also the names a
# user can override.
UNITS = {
    "price": "XOF/kg",
    "other_price": "XOF/kg",
    "future_price": "XOF/kg",
    "price_change": "fraction over the storage period",
    "storage_loss": "fraction of the stored quantity",
    "transport_loss": "fraction of the transported quantity",
    "monthly_rate": "fraction of the stock value per month",
    "bag_kg": "kg per bag",
    "bag_price": "XOF per bag",
    "transport_per_kg": "XOF/kg",
}
FRACTIONS = ("storage_loss", "transport_loss", "monthly_rate")
# An observed price has no range (P1): a range of P would leave the "store"
# formula without an obvious worst case, P being both a gain and a cost.
SINGLE_VALUES = ("price", "other_price")

CostName = Literal["storage_loss", "transport_loss", "monthly_rate", "transport_per_kg"]


class Reference(BaseModel):
    """A source cited by the selling costs of a zone profile."""

    model_config = ConfigDict(frozen=True)

    name: str
    url: str | None = None
    # Required, even when none is stated: saying so is part of the policy
    # on licences (ADR-0005, draft).
    licence: str = Field(min_length=1)
    as_of: date


class CostRange(BaseModel):
    """One cost of the profile: a range and the key of its source."""

    model_config = ConfigDict(frozen=True)

    low: float
    high: float
    source: str

    @model_validator(mode="after")
    def check_bounds(self) -> Self:
        if self.low > self.high:
            raise ValueError("low must not be greater than high")
        return self


class Bag(BaseModel):
    """Storage bag: capacity, price and the key of its source."""

    model_config = ConfigDict(frozen=True)

    kg: float = Field(gt=0)
    price: float = Field(ge=0)
    source: str


class Assumption(BaseModel):
    """A value used by the computation, with its source (EF-04)."""

    model_config = ConfigDict(frozen=True)

    name: str
    low: float
    high: float
    unit: str
    source: str  # source name, or USER
    url: str | None = None
    as_of: date

    @model_validator(mode="after")
    def check_bounds(self) -> Self:
        if self.low > self.high:
            raise ValueError("low must not be greater than high")
        return self


class SellingCosts(BaseModel):
    """The `selling_costs` part of a zone profile."""

    model_config = ConfigDict(frozen=True)

    zone: str
    sheet: str | None = None
    # Cost -> product (or ALL_PRODUCTS) -> range.
    storage_loss: dict[str, CostRange] = {}
    transport_loss: dict[str, CostRange] = {}
    monthly_rate: dict[str, CostRange] = {}
    transport_per_kg: dict[str, CostRange] = {}
    bag: dict[str, Bag] = {}
    min_years_for_change: int = Field(ge=1)
    references: dict[str, Reference]

    @model_validator(mode="after")
    def check_values(self) -> Self:
        for name in FRACTIONS:
            for product, cost in getattr(self, name).items():
                if cost.low < 0 or cost.high >= 1:
                    raise ValueError(f"{name} of {product} must lie in [0, 1)")
        for product, cost in self.transport_per_kg.items():
            if cost.low < 0:
                raise ValueError(f"transport_per_kg of {product} must not be negative")
        for name in (*FRACTIONS, "transport_per_kg", "bag"):
            for product, cost in getattr(self, name).items():
                if cost.source not in self.references:
                    raise ValueError(
                        f"{name} of {product} cites {cost.source}, "
                        "which is not in references"
                    )
        return self

    def cost(self, name: CostName, product: str) -> Assumption:
        """A cost of a product, or of all products, with its source."""
        cost = self._find(name, product)
        reference = self.references[cost.source]
        return Assumption(
            name=name,
            low=cost.low,
            high=cost.high,
            unit=UNITS[name],
            source=reference.name,
            url=reference.url,
            as_of=reference.as_of,
        )

    def bag_size_and_price(self, product: str) -> tuple[Assumption, Assumption]:
        """Capacity and price of the storage bag, with their source."""
        bag = self._find("bag", product)
        reference = self.references[bag.source]
        return tuple(
            Assumption(
                name=name,
                low=value,
                high=value,
                unit=UNITS[name],
                source=reference.name,
                url=reference.url,
                as_of=reference.as_of,
            )
            for name, value in (("bag_kg", bag.kg), ("bag_price", bag.price))
        )

    def _find(self, name: str, product: str) -> CostRange | Bag:
        by_product = getattr(self, name)
        found = by_product.get(product.strip().casefold(), by_product.get(ALL_PRODUCTS))
        if found is None:
            raise PriceError(
                f"No {name} for {product} in zone {self.zone}: "
                "give it in overrides to compute this option."
            )
        return found


class PriceChange(BaseModel):
    """Range of the past price changes over the storage period."""

    model_config = ConfigDict(frozen=True)

    low: float
    high: float
    years: list[int]

    def assumption(self, months: int, source: Source, as_of: date) -> Assumption:
        years = ", ".join(str(year) for year in self.years)
        return Assumption(
            name="price_change",
            low=self.low,
            high=self.high,
            unit=UNITS["price_change"],
            source=f"{source.name}, change over {months} months in {years}",
            url=source.url,
            as_of=as_of,
        )


class OptionResult(BaseModel):
    """Low and high net price of one selling option, and what they assume."""

    low: SourcedValue
    high: SourcedValue
    assumptions: list[Assumption]


def price_assumption(name: str, price: SourcedValue) -> Assumption:
    """A market price used by the computation, cited with its source and date."""
    return Assumption(
        name=name,
        low=price.value,
        high=price.value,
        unit=UNITS[name],
        source=price.source.name,
        url=price.source.url,
        as_of=price.as_of,
    )


def user_value(name: str, value: float | Sequence[float], today: date) -> Assumption:
    """A value given by the user in place of the profile or the price file."""
    if name not in UNITS:
        raise PriceError(f"Unknown override {name} (known: {', '.join(UNITS)}).")
    if isinstance(value, int | float) and not isinstance(value, bool):
        low = high = float(value)
    elif name in SINGLE_VALUES:
        raise PriceError(f"{name} takes one number, not a range.")
    elif isinstance(value, Sequence) and len(value) == 2:
        low, high = float(value[0]), float(value[1])
    else:
        raise PriceError(f"{name} takes a number or a pair [low, high].")
    if not (math.isfinite(low) and math.isfinite(high)) or low > high:
        raise PriceError(f"{name}: give finite numbers, low not above high.")
    if name in FRACTIONS and (low < 0 or high >= 1):
        raise PriceError(f"{name} is a fraction: it must lie in [0, 1).")
    if name == "price_change" and low <= -1:
        raise PriceError("price_change must be greater than -1.")
    if name == "bag_kg" and low <= 0:
        raise PriceError("bag_kg must be greater than 0.")
    if name not in (*FRACTIONS, "price_change") and low < 0:
        raise PriceError(f"{name} must not be negative.")
    return Assumption(
        name=name, low=low, high=high, unit=UNITS[name], source=USER, as_of=today
    )


def price_change(
    series: Sequence[SourcedValue], start_month: int, months: int, min_years: int
) -> PriceChange:
    """Smallest and largest change over `months`, from the past years of a series.

    Only the years before the year of the series' latest price count: the
    current year is the one being forecast. A year is that of the starting
    month; its later price may fall in the next year (November + 3 months).
    """
    by_month: dict[tuple[int, int], Decimal] = {}
    for price in series:
        key = (price.as_of.year, price.as_of.month)
        if key in by_month:
            raise PriceError(
                f"Two prices in {price.as_of:%Y-%m}: the price change is not computed."
            )
        by_month[key] = _exact(price.value)
    if not by_month:
        raise PriceError("No price series to compute the price change from.")
    first_year = min(year for year, _ in by_month)
    last_year = max(year for year, _ in by_month)
    changes: dict[int, Decimal] = {}
    for year in range(first_year, last_year):
        later_year, later_month = _add_months(year, start_month, months)
        start = by_month.get((year, start_month))
        later = by_month.get((later_year, later_month))
        if start and later:
            changes[year] = later / start - 1
    if len(changes) < min_years:
        raise PriceError(
            f"Only {len(changes)} past years have a price in month {start_month} "
            f"and {months} months later; at least {min_years} are needed to "
            "estimate the price change. Give future_price or price_change."
        )
    return PriceChange(
        low=float(min(changes.values())),
        high=float(max(changes.values())),
        years=sorted(changes),
    )


def sell_now(quantity_kg: float, price: Assumption) -> OptionResult:
    """Sell here now: P x Q."""
    q, p = _exact(quantity_kg), _exact(price.low)
    return _result(p * q, p * q, price.as_of, [price])


def store(
    quantity_kg: float,
    months: int,
    price: Assumption,
    storage_loss: Assumption,
    monthly_rate: Assumption,
    bag_kg: Assumption,
    bag_price: Assumption,
    change: Assumption | None = None,
    future_price: Assumption | None = None,
) -> OptionResult:
    """Store `months` months, then sell on the same market.

    The future price is P x (1 + change), unless the user gives it.
    """
    if (change is None) == (future_price is None):
        raise PriceError("Give either a price change or a future price.")
    q, n, p = _exact(quantity_kg), Decimal(months), _exact(price.low)
    if future_price is not None:
        future_low, future_high = _exact(future_price.low), _exact(future_price.high)
        assumed = future_price
    else:
        future_low = p * (1 + _exact(change.low))
        future_high = p * (1 + _exact(change.high))
        assumed = change
    # Worst case: smallest bags at the highest price, and the reverse.
    bags_worst = math.ceil(q / _exact(bag_kg.low)) * _exact(bag_price.high)
    bags_best = math.ceil(q / _exact(bag_kg.high)) * _exact(bag_price.low)
    low = (
        future_low * q * (1 - _exact(storage_loss.high))
        - p * q * _exact(monthly_rate.high) * n
        - bags_worst
    )
    high = (
        future_high * q * (1 - _exact(storage_loss.low))
        - p * q * _exact(monthly_rate.low) * n
        - bags_best
    )
    assumptions = [price, assumed, storage_loss, monthly_rate, bag_kg, bag_price]
    return _result(low, high, price.as_of, assumptions)


def other_market(
    quantity_kg: float,
    other_price: Assumption,
    transport_loss: Assumption,
    transport_per_kg: Assumption,
) -> OptionResult:
    """Carry the quantity to another market of the zone and sell it there."""
    q, p = _exact(quantity_kg), _exact(other_price.low)
    low = p * q * (1 - _exact(transport_loss.high)) - _exact(transport_per_kg.high) * q
    high = p * q * (1 - _exact(transport_loss.low)) - _exact(transport_per_kg.low) * q
    assumptions = [other_price, transport_loss, transport_per_kg]
    return _result(low, high, other_price.as_of, assumptions)


def describe(product: str, quantity_kg: float, options: dict[str, OptionResult]) -> str:
    """Text read by the model: each option, then each assumption with its source."""
    lines = [
        f"Net price of {quantity_kg:g} kg of {product}, in {CURRENCY}, low to high."
    ]
    for name, result in options.items():
        lines.append(
            f"{name}: {result.low.value:.0f} to {result.high.value:.0f} {CURRENCY}"
        )
        for assumption in result.assumptions:
            value = f"{assumption.low:g}"
            if assumption.high != assumption.low:
                value += f" to {assumption.high:g}"
            line = f"  {assumption.name}: {value} {assumption.unit}, source: {assumption.source}"
            if assumption.url:
                line += f" ({assumption.url})"
            lines.append(f"{line}, as of {assumption.as_of.isoformat()}")
    return "\n".join(lines)


def _exact(value: float | str) -> Decimal:
    # Through str: Decimal(0.1) would keep the binary error of the float.
    return Decimal(str(value))


def _add_months(year: int, month: int, months: int) -> tuple[int, int]:
    total = month - 1 + months
    return year + total // 12, total % 12 + 1


def _xof(value: Decimal) -> int:
    # Rounded once, at the end; a half goes up (selling-costs.md).
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _result(
    low: Decimal, high: Decimal, as_of: date, assumptions: list[Assumption]
) -> OptionResult:
    return OptionResult(
        low=SourcedValue(value=_xof(low), unit=CURRENCY, source=COMPUTED, as_of=as_of),
        high=SourcedValue(
            value=_xof(high), unit=CURRENCY, source=COMPUTED, as_of=as_of
        ),
        assumptions=assumptions,
    )
