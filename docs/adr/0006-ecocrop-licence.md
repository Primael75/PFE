# ADR-0006 - Use of the FAO EcoCrop data in the project

- **Status:** accepted by Messan on 5 December 2026 (#46 merged)
- **Date:** 4 December 2026
- **Proposed by:** Kadidiatou (task KD3, PFE-14)
- **Decider:** Messan (project lead)
- **Data:** `config/crops/ecocrop.yaml`, `docs/data/ecocrop-parameters.md`

## Context

Task KD3 copied the requirements of the four project crops (temperature,
rainfall, soil pH, crop cycle) from FAO EcoCrop data sheets: maize 2175,
sorghum 48747 (and 1982 for its rainfall), cassava 1420, cowpea 10835.
The crop suitability tool of team 1 (task A4, sprint 3) reads them.

The EcoCrop pages state no licence of their own, so the general FAO terms
of use apply. They allow use for research, teaching and non-commercial
purposes, if FAO is credited as source and copyright holder and FAO's
endorsement is not implied.

The project is a school project with no commercial purpose: these terms are
met. The data policy of `AGENTS.md` lists CC0, CC BY, CC BY-IGO and ODbL
only (policy from ADR-0005, still a draft), so the FAO terms need to be
added to it.

## Decision

1. The EcoCrop data are accepted in the project under the general FAO terms
   of use, which this non-commercial project meets. The same holds for the
   FAO publications cited by `config/zones/zone-a.yaml` (crop water needs,
   crop cycle), which fall under the same terms.
2. Every use cites FAO EcoCrop as source and copyright holder, with the link
   of the data sheet, as `docs/data/ecocrop-parameters.md` already does.
   No output of the project suggests that FAO endorses it.
3. The decision covers the EcoCrop records of the data sheet and the FAO
   publications of the zone profile. Another source with a
   licence outside the list of `AGENTS.md` needs its own decision.

## Consequences

- #46 (KD3) can be merged once this ADR is accepted; A4 can use the values.
- ENF-11 (licences of third-party components) records EcoCrop as
  "FAO general terms of use, ADR-0006".
- ADR-0005, when written, lists this decision.

## References

- FAO, Terms and conditions: https://www.fao.org/contact-us/terms/en/
- FAO EcoCrop: https://ecocrop.apps.fao.org/ecocrop/srv/en/home
- Review of Aissata on #46 (2 December 2026)
- `docs/data/ecocrop-parameters.md`, limit 5
