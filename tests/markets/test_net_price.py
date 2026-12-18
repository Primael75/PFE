"""The net_price tool, without Fred: the 10 hand-computed cases, the price
change, the zone profile, and the MCP tool on a small price file.

The cases of data/net_price_cases.csv were computed outside the project code
(docs/data/selling-costs.md): an expected value is never changed to make a
test pass.
"""

import csv
import re
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastmcp import Client
from pydantic import ValidationError

from agritech.core.tool_output import Source, SourcedValue
from agritech.markets import mcp_server
from agritech.markets.net_price import (
    UNITS,
    USER,
    Assumption,
    SellingCosts,
    other_market,
    price_change,
    sell_now,
    store,
    user_value,
)
from agritech.markets.prices import PriceError

CASES_FILE = Path(__file__).parent / "data" / "net_price_cases.csv"
CASES = list(csv.DictReader(CASES_FILE.open(encoding="utf-8")))
REAL_ZONES = mcp_server.ZONES_DIR
ZONE_A_COSTS = yaml.safe_load((REAL_ZONES / "zone-a.yaml").read_text("utf-8"))[
    "sources"
]["selling_costs"]
TODAY = date(2026, 12, 4)


def given(case, name, low, high=None):
    return Assumption(
        name=name,
        low=float(low),
        high=float(low if high is None else high),
        unit=UNITS[name],
        source=f"case {case}",
        as_of=TODAY,
    )


def option_of(row):
    case, q = row["case_id"], float(row["quantity_kg"])
    if row["option"] == "sell_now":
        return sell_now(q, given(case, "price", row["price_now"]))
    if row["option"] == "store":
        return store(
            q,
            int(row["months"]),
            given(case, "price", row["price_now"]),
            given(case, "storage_loss", row["loss_low"], row["loss_high"]),
            given(
                case, "monthly_rate", row["monthly_rate_low"], row["monthly_rate_high"]
            ),
            given(case, "bag_kg", row["bag_kg"]),
            given(case, "bag_price", row["bag_price"]),
            change=given(case, "price_change", row["change_low"], row["change_high"]),
        )
    return other_market(
        q,
        given(case, "other_price", row["price_other"]),
        given(case, "transport_loss", row["loss_low"], row["loss_high"]),
        given(case, "transport_per_kg", row["transport_low"], row["transport_high"]),
    )


# The 10 hand-computed cases


def test_ten_cases_are_listed():
    assert [row["case_id"] for row in CASES] == [f"C{i:02d}" for i in range(1, 11)]


@pytest.mark.parametrize("row", CASES, ids=[row["case_id"] for row in CASES])
def test_hand_computed_case(row):
    result = option_of(row)
    assert result.low.value == int(row["expected_low"])
    assert result.high.value == int(row["expected_high"])
    assert result.low.unit == "XOF"


def test_a_half_is_rounded_up():
    # C03: the exact low net price is 147,827.5.
    [c03] = [row for row in CASES if row["case_id"] == "C03"]
    assert option_of(c03).low.value == 147828


# Price change from past years

WFP = Source(name="Test WFP", url="https://example.org/wfp")


def series(*prices):
    return [
        SourcedValue(value=v, unit="XOF/kg", source=WFP, as_of=date(y, m, 15))
        for y, m, v in prices
    ]


def test_price_change_takes_the_range_of_past_years():
    history = series(
        (2023, 10, 250), (2024, 1, 275),
        (2024, 10, 200), (2025, 1, 280),
        (2025, 10, 300), (2026, 1, 330),
        (2026, 10, 300),
    )  # fmt: skip
    change = price_change(history, start_month=10, months=3, min_years=3)
    assert (change.low, change.high) == pytest.approx((0.1, 0.4))
    assert change.years == [2023, 2024, 2025]


def test_price_change_can_be_negative():
    history = series(
        (2023, 10, 200), (2024, 1, 180),
        (2024, 10, 250), (2025, 1, 200),
        (2025, 10, 100), (2026, 1, 105),
        (2026, 10, 300),
    )  # fmt: skip
    change = price_change(history, start_month=10, months=3, min_years=3)
    assert (change.low, change.high) == pytest.approx((-0.2, 0.05))


def test_price_change_needs_three_years():
    history = series(
        (2024, 10, 200), (2025, 1, 280),
        (2025, 10, 300), (2026, 1, 330),
        (2026, 10, 300),
    )  # fmt: skip
    with pytest.raises(PriceError, match="Only 2 past years"):
        price_change(history, start_month=10, months=3, min_years=3)


def test_price_change_counts_past_years_only():
    history = series(
        (2022, 1, 100), (2022, 4, 110),
        (2023, 1, 100), (2023, 4, 120),
        (2024, 1, 100), (2024, 4, 130),
        # The year of the latest price is the one being forecast.
        (2026, 1, 100), (2026, 4, 900),
        (2026, 10, 300),
    )  # fmt: skip
    change = price_change(history, start_month=1, months=3, min_years=3)
    assert change.years == [2022, 2023, 2024]
    assert change.high == pytest.approx(0.3)


def test_a_year_is_that_of_the_starting_month():
    history = series(
        (2023, 11, 100), (2024, 2, 110),
        (2024, 11, 100), (2025, 2, 120),
        (2025, 11, 100), (2026, 2, 130),
        (2026, 10, 300),
    )  # fmt: skip
    change = price_change(history, start_month=11, months=3, min_years=3)
    assert change.years == [2023, 2024, 2025]


# Zone profile


def test_zone_a_selling_costs_load():
    costs = mcp_server.load_selling_costs("zone-a")
    assert costs.min_years_for_change == 3
    assert costs.cost("storage_loss", "maize").low == 0.0306
    assert costs.cost("monthly_rate", "gari").high == 0.01583
    assert costs.cost("transport_per_kg", "maize").source.startswith("World Bank")


def test_every_zone_a_cost_cites_a_reference():
    references = ZONE_A_COSTS["references"]
    for name in ("storage_loss", "transport_loss", "monthly_rate", "bag"):
        for cost in ZONE_A_COSTS[name].values():
            assert cost["source"] in references
    for reference in references.values():
        assert reference["name"] and reference["url"] and reference["as_of"]
        assert reference["licence"]


# Valid as it is: each invalid case below changes one thing only.
VALID_COSTS = {
    "zone": "z",
    "min_years_for_change": 3,
    "storage_loss": {"maize": {"low": 0.1, "high": 0.1, "source": "x"}},
    "references": {"x": {"name": "X", "licence": "CC0", "as_of": "2026-01-01"}},
}


def test_valid_selling_costs_load():
    assert SellingCosts.model_validate(VALID_COSTS).cost("storage_loss", "maize")


@pytest.mark.parametrize(
    "change",
    [
        {"storage_loss": {"maize": {"low": 0.1, "high": 0.1, "source": "nowhere"}}},
        {"storage_loss": {"maize": {"low": 0.2, "high": 0.1, "source": "x"}}},
        {"monthly_rate": {"all": {"low": 0.5, "high": 1.0, "source": "x"}}},
        {"transport_per_kg": {"maize": {"low": -1, "high": 1, "source": "x"}}},
        {"bag": {"all": {"kg": 0, "price": 1000, "source": "x"}}},
        {"references": {"x": {"name": "X", "as_of": "2026-01-01"}}},
        {"references": {"x": {"name": "X", "licence": "", "as_of": "2026-01-01"}}},
    ],
    ids=[
        "unknown source",
        "low above high",
        "fraction of 1",
        "negative",
        "bag of 0 kg",
        "no licence",
        "empty licence",
    ],
)
def test_invalid_selling_costs_are_rejected(change):
    with pytest.raises(ValidationError):
        SellingCosts.model_validate({**VALID_COSTS, **change})


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("fuel", 3, "Unknown override fuel"),
        ("price", [300, 320], "one number"),
        ("transport_per_kg", [45, 30], "low not above high"),
        ("storage_loss", 1.0, "[0, 1)"),
        ("bag_kg", 0, "greater than 0"),
    ],
)
def test_invalid_overrides_are_rejected(name, value, message):
    with pytest.raises(PriceError, match=re.escape(message)):
        user_value(name, value, TODAY)


# MCP tool, on a small price file

HEADER = (
    "date,admin1,admin2,market,market_id,latitude,longitude,category,commodity,"
    "commodity_id,unit,priceflag,pricetype,currency,price,usdprice\n"
    "#date,#adm1+name,#adm2+name,#loc+market+name,#loc+market+code,#geo+lat,#geo+lon,"
    "#item+type,#item+name,#item+code,#item+unit,#item+price+flag,#item+price+type,"
    "#currency+code,#value,#value+usd\n"
)


def line(day, dept, market, commodity, price):
    return (
        f"{day},{dept},Commune,{market},1,9.3,2.6,cereals and tubers,{commodity},"
        f"1,KG,actual,Retail,XOF,{price},0.4\n"
    )


# Kandi, maize: +0.1, +0.4 and +0.1 over 3 months from October in 2023-2025,
# latest price 300 XOF/kg; Parakou 340 XOF/kg. With zone A's costs, the three
# options give cases C01, C03 and C07.
ROWS = [
    line("2023-10-15", "Alibori", "Kandi", "Maize (white)", 250),
    line("2024-01-15", "Alibori", "Kandi", "Maize (white)", 275),
    line("2024-10-15", "Alibori", "Kandi", "Maize (white)", 200),
    line("2025-01-15", "Alibori", "Kandi", "Maize (white)", 280),
    line("2025-10-15", "Alibori", "Kandi", "Maize (white)", 300),
    line("2026-01-15", "Alibori", "Kandi", "Maize (white)", 330),
    line("2026-10-15", "Alibori", "Kandi", "Maize (white)", 300),
    line("2026-10-15", "Borgou", "Parakou", "Maize (white)", 340),
    line("2026-10-15", "Alibori", "Kandi", "Sorghum", 350),
    line("2026-10-15", "Borgou", "Parakou", "Sorghum", 400),
]
# Fictitious zone: same prices, other costs, and a transport cost for all
# products. Only its profile differs.
ZONE_X_COSTS = {
    **ZONE_A_COSTS,
    "storage_loss": {"all": {"low": 0.1, "high": 0.1, "source": "survey_x"}},
    "transport_loss": {"all": {"low": 0.05, "high": 0.05, "source": "survey_x"}},
    "transport_per_kg": {"all": {"low": 10, "high": 10, "source": "survey_x"}},
    "references": {
        **ZONE_A_COSTS["references"],
        "survey_x": {
            "name": "Survey X",
            "url": "https://example.org/x",
            "licence": "CC BY 4.0",
            "as_of": TODAY,
        },
    },
}


def profile(zone, costs):
    return yaml.safe_dump(
        {
            "zone": {"id": zone},
            "communes": {"Alibori": ["Kandi"], "Borgou": ["Parakou"]},
            "sources": {
                "prices": {
                    **WFP.model_dump(),
                    "file": "prices.csv",
                    "products": {
                        "maize": {"default": "Maize (white)"},
                        "sorghum": {"default": "Sorghum"},
                    },
                },
                "selling_costs": costs,
            },
        },
        allow_unicode=True,
    )


@pytest.fixture
def price_file(tmp_path, monkeypatch):
    zones = tmp_path / "zones"
    files = tmp_path / "prices"
    zones.mkdir()
    files.mkdir()
    (zones / "zone-a.yaml").write_text(profile("zone-a", ZONE_A_COSTS), "utf-8")
    (zones / "zone-x.yaml").write_text(profile("zone-x", ZONE_X_COSTS), "utf-8")
    (files / "prices.csv").write_text(HEADER + "".join(ROWS), encoding="utf-8")
    monkeypatch.setattr(mcp_server, "ZONES_DIR", zones)
    monkeypatch.setenv("AGRITECH_PRICES_DIR", str(files))


async def call(**arguments):
    async with Client(mcp_server.mcp) as client:
        return await client.call_tool("net_price", arguments, raise_on_error=False)


def net(result):
    return {
        name: (option["low"]["value"], option["high"]["value"])
        for name, option in result.structured_content["options"].items()
    }


THREE_OPTIONS = {
    "product": "maize",
    "quantity_kg": 500,
    "market": "Kandi",
    "store_months": 3,
    "other_market": "Parakou",
}


@pytest.mark.anyio
async def test_tool_gives_the_three_options(price_file):
    result = await call(**THREE_OPTIONS)
    assert net(result) == {
        "sell_now": (150000, 150000),
        "store": (147828, 191824),
        "other_market": (147255, 147255),
    }
    options = result.structured_content["options"]
    assert options["store"]["months"] == 3
    assert options["other_market"]["market"] == "Parakou"
    assert "store: 147828 to 191824 XOF" in result.content[0].text


@pytest.mark.anyio
async def test_every_assumption_has_a_source(price_file):
    result = await call(**THREE_OPTIONS)
    for option in result.structured_content["options"].values():
        assert option["assumptions"]
        for assumption in option["assumptions"]:
            assert assumption["source"]
            assert assumption["as_of"]
    [change] = [
        a
        for a in result.structured_content["options"]["store"]["assumptions"]
        if a["name"] == "price_change"
    ]
    assert "2023, 2024, 2025" in change["source"]


@pytest.mark.anyio
async def test_missing_cost_is_an_explicit_error(price_file):
    # Zone A has no transport cost for sorghum.
    result = await call(
        product="sorghum", quantity_kg=500, market="Kandi", other_market="Parakou"
    )
    assert result.is_error
    assert "No transport_per_kg for sorghum" in result.content[0].text


@pytest.mark.anyio
async def test_override_is_cited_as_given_by_the_user(price_file):
    result = await call(
        product="sorghum",
        quantity_kg=500,
        market="Kandi",
        other_market="Parakou",
        overrides={"transport_per_kg": [30, 45]},
    )
    # 400 x 500 x (1 - 0.01) - transport x 500.
    assert net(result)["other_market"] == (175500, 183000)
    [transport] = [
        a
        for a in result.structured_content["options"]["other_market"]["assumptions"]
        if a["name"] == "transport_per_kg"
    ]
    assert (transport["low"], transport["high"]) == (30, 45)
    assert transport["source"] == USER


@pytest.mark.anyio
async def test_future_price_replaces_the_past_changes(price_file):
    result = await call(
        product="maize",
        quantity_kg=500,
        market="Kandi",
        store_months=3,
        overrides={"future_price": 360},
    )
    names = [
        a["name"] for a in result.structured_content["options"]["store"]["assumptions"]
    ]
    assert "future_price" in names and "price_change" not in names
    # 360 x 500 x (1 - 0.0306) - 300 x 500 x rate x 3 - 5 bags x 1000.
    assert net(result)["store"] == (162369, 162742)


@pytest.mark.anyio
async def test_another_zone_needs_only_its_profile(price_file):
    a = await call(**THREE_OPTIONS)
    x = await call(**THREE_OPTIONS, zone="zone-x")
    assert net(x)["sell_now"] == net(a)["sell_now"]
    assert net(x)["store"] != net(a)["store"]
    # 340 x 500 x (1 - 0.05) - 10 x 500.
    assert net(x)["other_market"] == (156500, 156500)
    # Its transport cost covers every product.
    sorghum = await call(
        zone="zone-x",
        product="sorghum",
        quantity_kg=500,
        market="Kandi",
        other_market="Parakou",
    )
    assert not sorghum.is_error


@pytest.mark.anyio
async def test_same_market_twice_is_an_error(price_file):
    result = await call(
        product="maize", quantity_kg=500, market="Kandi", other_market="KANDI"
    )
    assert result.is_error


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("market", "other_market"),
    [("Kandi", "Kandi (CBM)"), ("Kandi (CBM)", "Kandi")],
)
async def test_same_market_with_and_without_suffix_is_an_error(
    price_file, market, other_market
):
    result = await call(
        product="maize",
        quantity_kg=500,
        market=market,
        other_market=other_market,
        overrides={"price": 300, "other_price": 340},
    )
    assert result.is_error
    assert "must be another market" in result.content[0].text
