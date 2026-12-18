"""The market_prices tool, without Fred: domain, MCP tool, and genericity (H-G).

Small hand-built CSVs and profiles, written in a temporary folder. zone-x is a
fictitious country with its own departments, markets and WFP product names:
it must answer without any code change.
"""

from datetime import date

import pytest
import yaml
from fastmcp import Client

from agritech.core.tool_output import Source
from agritech.markets import mcp_server
from agritech.markets.prices import (
    PriceError,
    PriceSettings,
    find_market,
    monthly_prices,
    normalise,
)
from agritech.markets.wfp import read_prices

HEADER = (
    "date,admin1,admin2,market,market_id,latitude,longitude,category,commodity,"
    "commodity_id,unit,priceflag,pricetype,currency,price,usdprice\n"
    "#date,#adm1+name,#adm2+name,#loc+market+name,#loc+market+code,#geo+lat,#geo+lon,"
    "#item+type,#item+name,#item+code,#item+unit,#item+price+flag,#item+price+type,"
    "#currency+code,#value,#value+usd\n"
)
SOURCE_A = Source(name="Test prices A", url="https://example.org/prices-a")
PRODUCTS_A = {
    "maize": {"default": "Maize (white)", "yellow": "Maize (yellow)"},
    "sorghum": {"default": "Sorghum", "red": "Sorghum (red)"},
    "gari": {"default": "Cassava meal (gari)"},
    "white_beans": {"default": "Beans (white)"},
}


def line(day, dept, market, commodity, price, unit="KG", currency="XOF", kind="Retail"):
    return (
        f"{day},{dept},Commune,{market},1,9.3,2.6,cereals and tubers,{commodity},"
        f"1,{unit},actual,{kind},{currency},{price},0.4\n"
    )


ROWS_A = [
    line("2026-08-15", "Borgou", "Parakou", "Maize (white)", 250),
    line("2026-09-15", "Borgou", "Parakou", "Maize (white)", 260),
    line("2026-10-15", "Borgou", "Parakou", "Maize (white)", 270),
    line("2026-10-15", "Borgou", "Parakou", "Maize (white)", 200, kind="Wholesale"),
    line("2026-10-15", "Borgou", "Parakou", "Maize (yellow)", 300),
    line("2026-10-15", "Borgou", "Parakou", "Sorghum", 280),
    line("2026-10-15", "Borgou", "Parakou", "Sorghum (red)", 310),
    line("2026-10-15", "Atakora", "Kérou", "Maize (white)", 240),
    line("2026-10-15", "Atakora", "Kérou", "Beans (white)", 30000, unit="Bag"),
    line("2026-10-15", "Atakora", "Kérou", "Cassava meal (gari)", 0.5, currency="USD"),
    line("2026-10-15", "Littoral", "Dantokpa", "Maize (white)", 230),
]
# Fictitious country: other departments, markets and WFP product names.
ROWS_X = [
    line("2025-01-15", "North", "Alpha", "Millet (pearl)", 410),
    line("2025-02-15", "North", "Alpha", "Millet (pearl)", 420),
    line("2025-02-15", "North", "Alpha", "Maize (local)", 330),
]


def profile(zone, departments, prices=None):
    raw = {"zone": {"id": zone}, "communes": {d: ["Town"] for d in departments}}
    raw["sources"] = {"prices": prices} if prices else {}
    return yaml.safe_dump(raw, allow_unicode=True)


@pytest.fixture(autouse=True)
def sample_data(tmp_path, monkeypatch):
    zones = tmp_path / "zones"
    files = tmp_path / "prices"
    zones.mkdir()
    files.mkdir()
    (zones / "zone-a.yaml").write_text(
        profile(
            "zone-a",
            ["Borgou", "Atakora"],
            {**SOURCE_A.model_dump(), "file": "prices_a.csv", "products": PRODUCTS_A},
        ),
        encoding="utf-8",
    )
    (zones / "zone-x.yaml").write_text(
        profile(
            "zone-x",
            ["North", "South"],
            {
                "name": "Test prices X",
                "file": "prices_x.csv",
                "products": {
                    "millet": {"default": "Millet (pearl)"},
                    "maize": {"default": "Maize (local)"},
                },
            },
        ),
        encoding="utf-8",
    )
    (zones / "zone-n.yaml").write_text(profile("zone-n", ["Borgou"]), "utf-8")
    (zones / "zone-m.yaml").write_text(
        profile(
            "zone-m",
            ["Borgou"],
            {"name": "Gone", "file": "missing.csv", "products": PRODUCTS_A},
        ),
        "utf-8",
    )
    (files / "prices_a.csv").write_text(HEADER + "".join(ROWS_A), encoding="utf-8")
    (files / "prices_x.csv").write_text(HEADER + "".join(ROWS_X), encoding="utf-8")
    monkeypatch.setattr(mcp_server, "ZONES_DIR", zones)
    monkeypatch.setenv("AGRITECH_PRICES_DIR", str(files))
    return files


@pytest.fixture
def rows(sample_data):
    return list(read_prices(sample_data / "prices_a.csv"))


async def call(**arguments):
    async with Client(mcp_server.mcp) as client:
        return await client.call_tool("market_prices", arguments, raise_on_error=False)


async def error_of(**arguments):
    result = await call(**arguments)
    assert result.is_error
    return result.content[0].text


def months(result):
    return [(v["as_of"], v["value"]) for v in result.structured_content["series"]]


# Domain


def test_series_is_retail_oldest_first_in_xof_per_kg(rows):
    series = monthly_prices(rows, "Parakou", "Maize (white)", SOURCE_A)
    assert [(v.as_of, v.value) for v in series] == [
        (date(2026, 8, 15), 250.0),
        (date(2026, 9, 15), 260.0),
        (date(2026, 10, 15), 270.0),  # not the wholesale 200
    ]
    assert {v.unit for v in series} == {"XOF/kg"}
    assert all(v.source == SOURCE_A and v.uncertainty is None for v in series)


def test_start_and_end_bound_the_series(rows):
    series = monthly_prices(
        rows, "Parakou", "Maize (white)", SOURCE_A, date(2026, 9, 1), date(2026, 9, 30)
    )
    assert [v.as_of for v in series] == [date(2026, 9, 15)]


def test_market_name_ignores_case_spaces_and_accents(rows):
    assert normalise("  KEROU ") == normalise("Kérou")
    assert find_market(rows, "Kerou", frozenset({"Atakora"})) == "Kérou"


def market_rows(tmp_path, *markets):
    """Rows of a small price file: one maize price per (department, market)."""
    path = tmp_path / "markets.csv"
    lines = [line("2026-10-15", d, m, "Maize (white)", 250) for d, m in markets]
    path.write_text(HEADER + "".join(lines), encoding="utf-8")
    return list(read_prices(path))


@pytest.mark.parametrize(
    "name", ["Malanville", " malanville ", "Malanville (CBM)", "MALANVILLE (cbm)"]
)
def test_market_name_without_suffix_is_found(tmp_path, name):
    rows = market_rows(tmp_path, ("Alibori", "Malanville (CBM)"))
    assert find_market(rows, name, frozenset({"Alibori"})) == "Malanville (CBM)"


@pytest.mark.parametrize("name", ["Malan", "Malanville (XYZ)", "CBM"])
def test_part_of_a_name_or_another_suffix_is_not_found(tmp_path, name):
    rows = market_rows(tmp_path, ("Alibori", "Malanville (CBM)"))
    with pytest.raises(PriceError, match="is not a market of the price file"):
        find_market(rows, name, frozenset({"Alibori"}))


def test_full_name_wins_over_a_name_without_suffix(tmp_path):
    rows = market_rows(tmp_path, ("Alibori", "Kandi"), ("Alibori", "Kandi (CBM)"))
    zone = frozenset({"Alibori"})
    assert find_market(rows, "Kandi", zone) == "Kandi"
    assert find_market(rows, "Kandi (CBM)", zone) == "Kandi (CBM)"


def test_only_the_markets_of_the_zone_make_a_name_ambiguous(tmp_path):
    rows = market_rows(tmp_path, ("Alibori", "Kandi (CBM)"), ("Zou", "Kandi (Sud)"))
    assert find_market(rows, "Kandi", frozenset({"Alibori"})) == "Kandi (CBM)"


def test_unknown_variety_is_an_error():
    settings = PriceSettings(
        zone="zone-a",
        departments=frozenset(),
        source=SOURCE_A,
        file="f.csv",
        products=PRODUCTS_A,
    )
    assert settings.commodity("Maize", "Yellow") == "Maize (yellow)"
    with pytest.raises(PriceError, match="No variety red for maize"):
        settings.commodity("maize", "red")


# MCP tool


@pytest.mark.anyio
async def test_tool_returns_the_sourced_series():
    result = await call(market="parakou", product="maize")
    assert not result.is_error
    content = result.structured_content
    assert (content["market"], content["commodity"]) == ("Parakou", "Maize (white)")
    assert months(result) == [
        ("2026-08-15", 250.0),
        ("2026-09-15", 260.0),
        ("2026-10-15", 270.0),
    ]
    first = content["series"][0]
    assert first["unit"] == "XOF/kg"
    assert first["source"] == SOURCE_A.model_dump()
    assert first["uncertainty"] is None
    text = result.content[0].text
    assert "Test prices A (https://example.org/prices-a)" in text
    assert "2026-10-15: 270.0 XOF/kg" in text


@pytest.mark.anyio
async def test_tool_filters_on_start_and_end():
    result = await call(
        market="Parakou", product="maize", start="2026-09-01", end="2026-10-31"
    )
    assert [day for day, _ in months(result)] == ["2026-09-15", "2026-10-15"]


@pytest.mark.anyio
async def test_yellow_maize_is_kept_apart_from_white_maize():
    result = await call(market="Parakou", product="maize", variety="yellow")
    assert result.structured_content["commodity"] == "Maize (yellow)"
    assert months(result) == [("2026-10-15", 300.0)]


@pytest.mark.anyio
async def test_red_sorghum_is_kept_apart_from_sorghum():
    plain = await call(market="Parakou", product="sorghum")
    red = await call(market="Parakou", product="sorghum", variety="red")
    assert months(plain) == [("2026-10-15", 280.0)]
    assert months(red) == [("2026-10-15", 310.0)]
    assert red.structured_content["commodity"] == "Sorghum (red)"


@pytest.mark.anyio
async def test_kerou_finds_kerou_with_its_accent():
    result = await call(market="Kerou", product="maize")
    assert result.structured_content["market"] == "Kérou"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"zone": "zone-z"}, "Unknown zone zone-z"),
        ({"zone": "../zones/zone-a"}, "Unknown zone"),
        ({"zone": "zone-n"}, "Zone zone-n declares no price source"),
        ({"zone": "zone-m"}, "No price file missing.csv for zone zone-m"),
        ({"market": "Atlantis"}, "Atlantis is not a market of the price file"),
        ({"market": "Dantokpa"}, "Dantokpa is not a market of the zone"),
        ({"product": "rice"}, "rice is not a product of zone zone-a"),
        ({"variety": "purple"}, "No variety purple for maize"),
        ({"product": "gari", "market": "Parakou"}, "No retail price of Cassava meal"),
        ({"start": "2027-01-01"}, "No price of Maize (white) at Parakou between"),
        ({"product": "white_beans", "market": "Kérou"}, "in XOF per Bag"),
        ({"product": "gari", "market": "Kérou"}, "in USD per KG"),
    ],
)
async def test_missing_data_is_an_explicit_error(arguments, message):
    text = await error_of(**({"market": "Parakou", "product": "maize"} | arguments))
    assert message in text


@pytest.mark.anyio
async def test_unknown_product_lists_the_known_ones():
    text = await error_of(market="Parakou", product="rice")
    assert "gari, maize, sorghum, white_beans" in text


@pytest.mark.anyio
async def test_ambiguous_market_name_lists_the_markets(sample_data):
    more = [
        line("2026-10-15", "Borgou", market, "Maize (white)", 250)
        for market in ("Nikki (CBM)", "Nikki (Centre)")
    ]
    with (sample_data / "prices_a.csv").open("a", encoding="utf-8") as file:
        file.writelines(more)
    text = await error_of(market="Nikki", product="maize")
    assert "Nikki matches several markets" in text
    assert "Nikki (CBM), Nikki (Centre)" in text


# H-G: another country needs a profile and a file, not a code change


@pytest.mark.anyio
async def test_another_country_answers_from_its_own_profile():
    millet = await call(zone="zone-x", market="ALPHA", product="millet")
    maize = await call(zone="zone-x", market="Alpha", product="maize")
    assert months(millet) == [("2025-01-15", 410.0), ("2025-02-15", 420.0)]
    assert maize.structured_content["commodity"] == "Maize (local)"
    assert maize.structured_content["series"][0]["source"]["name"] == "Test prices X"
    # Its markets are not zone A's, and zone A's products are not its own.
    assert "not a market of the price file" in await error_of(
        zone="zone-x", market="Parakou", product="maize"
    )
    assert "not a product of zone zone-x" in await error_of(
        zone="zone-x", market="Alpha", product="gari"
    )
