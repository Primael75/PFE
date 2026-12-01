# markets

## Purpose
Market prices, net gain of each selling option (sell here now, store,
sell on another market), price forecast at one to three months, and a
price checker for a buyer's offer.

## Owner
Team 3 (Markets).

## Provides
Price trend per crop, to team 1.

## Status
- `wfp.py`: reads the WFP price file for Benin and lists the markets
  covering our crops, with their first and last dates (H-T5). Run by
  `scripts/ht5_wfp_prices.py`, see `docs/trials/ht5-prices.md`.
- `prices.py`: monthly retail price series of a product on a market.
  Domain code, no I/O.
- `mcp_server.py`: the MCP tool `market_prices` (below).
- Net gain, forecast and price checker: next tools.

## Tool `market_prices` (EF-19)

Monthly retail prices of a product on a market of the zone, from the WFP
price file named in the zone profile, one sourced value per month.

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `market` | text | `"Parakou"` | a market of the price file whose department is a key of the profile's `communes`; case, surrounding spaces and accents are ignored (`"Kerou"` finds `Kérou`) |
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
market outside the zone; product or variety not in the profile (the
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
