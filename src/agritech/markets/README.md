# markets

## Purpose
Market prices, net gain of each selling option (sell here now, store,
sell on another market), price forecast at one to three months, and a
price checker for a buyer's offer.

## Owner
Team 3 (Markets).

## Provides
- MCP tool `market_prices` (M2): monthly price series of a product on a
  market. Used by the Markets agent and by `net_price`.
- MCP tool `net_price` (M3): net price of three selling options. Feeds the
  recommendation of the Markets agent (EF-22, sprint 3).

Zone A v1 has 18 WFP markets, 17 with recent prices
(`docs/data/wfp-prices-benin.md`).

## Status
- `wfp.py`: reads the WFP price file for Benin and lists the markets
  covering our crops, with their first and last dates (H-T5). Run by
  `scripts/ht5_wfp_prices.py`, see `docs/trials/ht5-prices.md`.
- `prices.py`: monthly retail price series of a product on a market.
  Domain code, no I/O.
- `net_price.py`: net price of the selling options, price change from past
  years, selling costs of the zone profile. Domain code, no I/O.
- `mcp_server.py`: the MCP tools `market_prices` and `net_price` (below).
- Forecast and price checker: next tools.

## Tool `market_prices` (EF-19)

Monthly retail prices of a product on a market of the zone, from the WFP
price file named in the zone profile, one sourced value per month.

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `market` | text | `"Parakou"` | a market of the price file whose department is a key of the profile's `communes`; case, surrounding spaces and accents are ignored (`"Kerou"` finds `Kérou`), and WFP's suffix in parentheses can be left out (`"Malanville"` finds `Malanville (CBM)`) |
| `product` | text | `"maize"` | a product of `sources.prices.products` in the profile |
| `zone` | text | `"zone-a"` (default) | a profile `config/zones/<zone>.yaml`; lowercase letters, digits and hyphens only |
| `variety` | text | `"yellow"` | a variety of the product in the profile; default: its `default` variety |
| `start`, `end` | ISO date | `"2026-08-01"` | optional, both included |

Products of zone A: `maize` (`Maize (white)`; `yellow`: `Maize (yellow)`),
`sorghum` (`Sorghum`; `red`: `Sorghum (red)`), `gari` (`Cassava meal (gari)`),
`white_beans` (`Beans (white)`). Two varieties are never mixed in a series.
The old `Maize` series, stopped in 2019, is not used.

### Output

An object with `market` (as spelled by WFP), `product`, `variety`,
`commodity` (the WFP name) and `series`: one `SourcedValue` per month,
oldest first.

| Field | Content |
| --- | --- |
| `value` | retail price |
| `unit` | `XOF/kg` |
| `source` | the profile's `sources.prices` name and URL |
| `as_of` | date of the price (WFP dates monthly prices on the 15th) |
| `uncertainty` | none |

The text read by the model gives the source once, then one `date: value
XOF/kg` line per month.

Explicit errors, never an invented value (ENF-03): unknown zone; zone
without a `prices` entry; price file not found; market not in the file;
market outside the zone; name that matches several markets of the zone (the
message lists them); product or variety not in the profile (the
message lists the known ones); no retail price of the product at this
market; empty series between `start` and `end`; unit or currency not
converted.

### Harmonised unit

Every price is returned in XOF/kg. Only a WFP row with unit `KG` and
currency `XOF` is accepted, with its value unchanged: in the Benin file
(checked on 2026-12-01) every retail and wholesale row of the six series
above is in `KG` and `XOF`. Any other unit (`L`, a bag...) or currency is
an explicit error: no conversion factor is assumed. A new case is added
to `HARMONISED` in `prices.py` only with a documented factor.

### Configuration

The zone profile declares the source, the file and the WFP names:

```yaml
sources:
  prices:
    name: WFP food prices for Benin (World Food Programme, via HDX)
    url: https://data.humdata.org/dataset/wfp-food-prices-for-benin
    licence: CC BY-IGO
    file: wfp_food_prices_ben.csv
    products:
      maize: {default: "Maize (white)", yellow: "Maize (yellow)"}
```

The file is read in `AGRITECH_PRICES_DIR` (`.env.example`). The profile and
the file are read on every call: a change applies without a restart. A new
zone or country needs a profile and its WFP file, with its own product names
and departments, and no code change (tested with a fictitious country in
`tests/markets/test_prices.py`).

### Example call

From the repository root, on the WFP file downloaded by
`scripts/ht5_wfp_prices.py` into `downloads/`:

```bash
uv run python scripts/call_market_prices.py --market parakou --product maize --start 2026-08-01
```

Result (source shortened here, given in full on every value):

```json
{
  "market": "Parakou",
  "product": "maize",
  "variety": "default",
  "commodity": "Maize (white)",
  "series": [
    {"value": 179.0, "unit": "XOF/kg", "source": {"name": "WFP food prices for Benin (World Food Programme, via HDX)", "url": "https://data.humdata.org/dataset/wfp-food-prices-for-benin"}, "as_of": "2026-08-15", "uncertainty": null},
    {"value": 167.25, "unit": "XOF/kg", "source": {...}, "as_of": "2026-09-15", "uncertainty": null},
    {"value": 171.75, "unit": "XOF/kg", "source": {...}, "as_of": "2026-10-15", "uncertainty": null}
  ]
}
```

Checked against the three `Parakou`, `Maize (white)`, `Retail` rows of the
CSV. Without `--market`, the script calls the tool for every market of the
zone and every product and variety: 17 markets answer up to 2026-10; N'Dali
returns its old series (14 months, last 2016-02) and an explicit error for
yellow maize and red sorghum, never reported there.

### Serve it

```bash
uv run uvicorn agritech.markets.mcp_server:create_app --factory --port 8002
```

### Limits

- The whole CSV (17 MB, 148,000 rows) is read on every call: about 1 s
  per call on a laptop, under the 3 s of ENF-01. No cache.
- Retail prices only; WFP's price flag (`actual`, ...) is not read: every
  row of the Benin file is `actual`.
- Monthly prices, one per market and month in the Benin file; the tool
  does not check that a month appears only once.
- No uncertainty: WFP gives none; a market price is not the farm-gate
  price.
- `white_beans` is assumed to be white cowpea (see `wfp.py`).
- `sorghum` (`Sorghum`) and `red` (`Sorghum (red)`) cover different
  periods at some markets (Bassila: 16 months against 84).

### Deviations from the template

None from an ADR. As in the Sowing server, the data folder comes from an
environment variable. The tool returns a series: its structured content is
an object holding a list of `SourcedValue`, not a single one. The profile is
read by `mcp_server.py` itself, not by `sowing/zone_profile.py`, which
imports xclim.

## Tool `net_price` (EF-21)

For a quantity of a product, the net price of three ways of selling it,
as a low and a high value in XOF, with every value used and its source.
The formulas, the zone A values and their sources are in
`docs/data/selling-costs.md`, the specification of the computation.

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `product` | text | `"maize"` | a product of `sources.prices.products` in the profile |
| `quantity_kg` | number | `500` | greater than 0 |
| `market` | text | `"Parakou"` | the market where the farmer is, as for `market_prices` |
| `zone` | text | `"zone-a"` (default) | a profile `config/zones/<zone>.yaml` |
| `variety` | text | `"yellow"` | as for `market_prices` |
| `store_months` | integer | `3` | at least 1; adds the option "store" |
| `other_market` | text | `"Parakou"` | another market of the zone; adds the option "other market" |
| `overrides` | object | `{"future_price": 360}` | values given by the user (below) |

### Options

| Option | Low net price | High net price |
| --- | --- | --- |
| `sell_now` | `P x Q` | `P x Q` |
| `store` | `P x (1 + change_low) x Q x (1 - storage_loss_high) - P x Q x monthly_rate_high x n - bags` | `P x (1 + change_high) x Q x (1 - storage_loss_low) - P x Q x monthly_rate_low x n - bags` |
| `other_market` | `P_M x Q x (1 - transport_loss_high) - transport_high x Q` | `P_M x Q x (1 - transport_loss_low) - transport_low x Q` |

`P` and `P_M` are the latest prices of `market` and `other_market`
(`monthly_prices`). `bags` is `ceil(Q / bag_kg) x bag_price`, with the
smallest bag and the highest price for the low value. The low value takes
every cost at its worst, the high value at its best. The computation is
exact (`Decimal`) and rounded once, at the end, to the nearest XOF, a half
going up.

`sell_now` is always computed. A missing price or cost makes the whole call
an explicit error, never a default value.

### Price change, for `store`

No forecast exists yet (EF-20). For each past year with a price on `market`
in the month of `P` and `n` months later, `change = later / start - 1`; the
range is the smallest and the largest change. Only the years before the
year of the latest price count; a year is that of its starting month, so
November 2025 to February 2026 counts when the latest price is of 2026. At
least `min_years_for_change` years (3 in zone A) are needed. The assumption
names the years used.

### Overrides

Each key replaces a value of the profile or of the price file; its
source becomes "value given by the user". A number, or a pair
`[low, high]`.

| Key | Unit | Replaces |
| --- | --- | --- |
| `price` | XOF/kg | `P`; one number only |
| `other_price` | XOF/kg | `P_M`; one number only |
| `future_price` | XOF/kg | `P x (1 + change)` |
| `price_change` | fraction | the change from past years |
| `storage_loss`, `transport_loss`, `monthly_rate` | fraction in [0, 1) | the profile's value |
| `bag_kg`, `bag_price` | kg, XOF per bag | the profile's bag |
| `transport_per_kg` | XOF/kg | the profile's value |

A price has no range: `P` is both a gain and a cost in `store`, which
would leave no obvious worst case. `future_price` and `price_change`
cannot both be given. An unknown key is an error that lists the known ones.
The price file and the costs are read only for the values not given.

### Output

An object with `zone`, `market`, `product`, `variety`, `commodity`,
`quantity_kg` and `options`: one entry per option computed, each with
`low` and `high` (`SourcedValue`, unit `XOF`, for the whole quantity,
dated by the price used), `assumptions` (each with `name`, `low`, `high`,
`unit`, `source`, `url`, `as_of`), plus `months` for `store` and `market`
for `other_market`. The text read by the model gives each option, then
each assumption with its source.

Explicit errors (ENF-03): as for `market_prices` (zone, product, market,
price file, prices); fewer past years than required for the change; a cost
absent from the profile for this product (for example transport of
sorghum in zone A; the message says to give it in `overrides`); invalid
selling costs in the profile; an invalid override; the same market twice.

### Configuration

The zone profile holds every cost, with its range and its source key, in
`sources.selling_costs`; `references` gives each source its name, URL,
licence and date of reading. The licence is required, even when none is
stated: the section cites several sources, so the profile test checks a
licence per reference, not one for the section. A cost is looked up for
the product, then for `all`. A
new zone needs its own section and no code change (tested with a
fictitious zone in `tests/markets/test_net_price.py`).

```yaml
sources:
  selling_costs:
    sheet: docs/data/selling-costs.md
    storage_loss:
      maize: {low: 0.0306, high: 0.0306, source: aphlis_maize_2022}
    monthly_rate:
      all: {low: 0.015, high: 0.01583, source: warrantage_borgou_2021}
    bag:
      all: {kg: 100, price: 1000, source: espaceagro_bag_2016}
    min_years_for_change: 3
    references:
      aphlis_maize_2022: {name: "APHLIS, Benin, maize, 2022", url: "https://aphlis.net/en/data/tables/overview/BJ/maize/2022", licence: "None stated (copyright NRI); terms of use to check before the pilot (ENF-11)", as_of: 2026-12-04}
```

### Example

500 kg of maize at Malanville, stored 3 months or sold in Parakou, on the
WFP file of `downloads/` (prices up to 2026-10):

```text
net_price(product="maize", quantity_kg=500, market="Malanville",
          store_months=3, other_market="Parakou")
```

| Option | Low (XOF) | High (XOF) | Main assumptions |
| --- | ---: | ---: | --- |
| `sell_now` | 57,900 | 57,900 | P = 115.8 XOF/kg (WFP, 2026-10-15) |
| `store` | 38,556 | 75,785 | change -17.5 % to +48.6 % over 3 months, from 10 past years |
| `other_market` | 64,518 | 64,518 | P_M = 171.75 XOF/kg at Parakou; transport 39.88 XOF/kg |

### Limits

- From `docs/data/selling-costs.md`: the storage loss is applied once,
  whatever the duration; the APHLIS terms of use are to be checked before
  the pilot (ENF-11); transport does not depend on distance and is a
  Sub-Saharan average from a model; no market fee, tax or handling cost;
  a fixed exchange rate for the transport cost.
- Zone A covers no loss for `gari` and `white_beans` and no transport
  for sorghum, gari and white beans: the user gives them in `overrides`.
- The past changes are not a forecast: a wide range is expected.
- Market names are those of the WFP file, matched as for `market_prices`.
- The whole price file is read on every call, as for `market_prices`.

### Deviations from the template

None from an ADR. As for `market_prices`, the structured content is an
object, here one entry per option, each holding two `SourcedValue` and
the list of assumptions, not a single `SourcedValue`.
