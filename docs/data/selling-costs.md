# Selling costs: losses, storage, transport

Data sheet for the tool `net_price` (EF-21, task M3). Every cost used by the
tool comes from this sheet, through the zone profile; none is written in the
code. A user can replace any value with their own: the answer then names
"value given by the user" as its source.

Checked on 4 December 2026.

## How the net price is computed

For a quantity `Q` (kg) and a price `P` (XOF/kg). Each cost is a range
(low, high); the low net price takes every cost at its worst, the high net
price at its best. Rounding to the nearest XOF at the end only: the
computation is exact (decimal numbers, not binary floats) and a half is
rounded up, so 147,827.5 gives 147,828.

| Option | Low net price | High net price |
| --- | --- | --- |
| Sell here now | `P x Q` | `P x Q` |
| Store `n` months | `P x (1 + change_low) x Q x (1 - storage_loss_high) - P x Q x monthly_rate_high x n - bags` | `P x (1 + change_high) x Q x (1 - storage_loss_low) - P x Q x monthly_rate_low x n - bags` |
| Sell on market `M` | `P_M x Q x (1 - transport_loss_high) - transport_high x Q` | `P_M x Q x (1 - transport_loss_low) - transport_low x Q` |

- `bags` = number of bags needed (`ceil(Q / bag_kg)`) x `bag_price`.
- `change` is the price change over `n` months, from the past years of the
  same market and the same starting month (see "Future price"), unless the
  user gives a price.
- `P` and `P_M` are the latest prices of `market_prices` (WFP), in XOF/kg.

## Future price, for the option "store n months"

No price forecast exists yet (EF-20, later sprint). The tool uses the past:
for each past year with a price in the starting month and `n` months later on
the same market, `change = price(n months later) / price(start) - 1`. The low
and high of the range are the smallest and the largest of these changes.
At least 3 years are required; with fewer, the tool returns an explicit
error (ENF-03). Source: the WFP series already used by `market_prices`
(`docs/data/wfp-prices-benin.md`).

## Zone A values

| Cost | Product | Low | High | Unit | Source | Quality |
| --- | --- | ---: | ---: | --- | --- | --- |
| Storage loss | maize | 3.06 | 3.06 | % of the stored quantity | APHLIS, Benin, maize, 2022, stage "Household-level storage" | Good: Benin, recent; no storage duration given |
| Storage loss | sorghum | 0 | 0 | % | APHLIS, Benin, sorghum, 2021, stage "Household-level storage" | Good: Benin; no storage duration given |
| Transport loss | maize | 1.65 | 1.65 | % of the transported quantity | APHLIS, Benin, maize, 2022, stage "Transport to market" | Good |
| Transport loss | sorghum | 1 | 1 | % | APHLIS, Benin, sorghum, 2021, stage "Transport to market" | Good |
| Cost of money while stored | all | 1.5 | 1.583 | % of the stock value per month | Warrantage credit rates in Borgou, 2020-2021 campaign: SIA N'Son 1.5 %, CLCAM 1.583 % per month (impact study of warrantage on maize producers in Borgou) | Good: zone A, recent |
| Storage bag | all | 1,000 | 1,000 | XOF per 100 kg bag | Triple-layer hermetic bag, seller's listing on EspaceAgro, 2016 | Weak: one listing, old |
| Transport | maize | 39.88 | 39.88 | XOF/kg | World Bank, *Transport Connectivity for Food Security in Africa* (2025), Table 3.2: maize, 66 US$/tonne, Sub-Saharan Africa average, CC BY 3.0 IGO; converted at 1 EUR = 655.957 XOF (fixed parity) and 1 EUR = 1.0856 USD (ECB, 2 December 2026, as in ADR-0004) | Weak: regional average, model output, does not depend on distance |

Not covered in zone A, so the tool returns an explicit error unless the user
gives the value: losses for `gari` and `white_beans` (APHLIS covers
cereals); transport for sorghum, gari and white beans.

## Limits

- **APHLIS gives no storage duration.** The storage loss is applied once,
  whatever `n` is. A longer storage probably loses more: to refine when a
  source gives losses per month.
- **APHLIS licence.** The pages show "© NRI" and no licence. Using a few
  published percentages with their source is citation, but the terms of use
  must be checked before the pilot (ENF-11).
- **Transport does not depend on distance yet.** The tool can take a cost per
  tonne-km and a distance between markets from the zone profile; zone A has
  no sourced cost per tonne-km. One road distance is sourced: Malanville to
  Parakou, 320 km (Logistics Cluster, Benin logistics capacity assessment,
  section 2.3).
- **Transport cost from a model, for the whole of Sub-Saharan Africa.** It
  includes operating costs and non-tariff barriers. Replace it with a
  Benin figure as soon as one is found.
- **No market fee, tax or handling cost** is counted: none is sourced.
- **Exchange rate.** The USD to XOF rate is fixed in the profile with its
  date; a later rate changes the transport cost slightly.

## Sources

- APHLIS (African Postharvest Losses Information System), Natural Resources
  Institute: https://aphlis.net/en/data/tables/overview/BJ/maize/2022 and
  https://www.aphlis.net/en/data/tables/overview/BJ/sorghum/2021, read on
  4 December 2026.
- Warrantage rates, Borgou: "Evaluation d'impact du warrantage sur la
  productivité et le revenu agricole des producteurs de maïs dans le
  département du Borgou au Nord-Est du Bénin",
  https://www.researchgate.net/publication/385884306.
- Storage bag: EspaceAgro listing 224386,
  https://www.espaceagro.com/conditionnement/sacs-a-triple-fonds-pour-stock_i224386.html.
- World Bank, Kunaka, Abate, Lonla and Molla, *Transport Connectivity for
  Food Security in Africa: Strengthening Supply Chains*, 2025, Table 3.2,
  p. 47, CC BY 3.0 IGO:
  https://documents1.worldbank.org/curated/en/099013125143525383/pdf/P17993919896090b31b8c71d9df51feffc3.pdf.
- Logistics Cluster, Benin, 2.3 Road network:
  https://dlca.logcluster.org/print-preview-current-section/3596.
- WFP prices: `docs/data/wfp-prices-benin.md`.
