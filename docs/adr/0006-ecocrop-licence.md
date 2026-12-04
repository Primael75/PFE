# ADR-0006 - Use of the FAO EcoCrop data under the general FAO terms

- **Status:** proposed, to be accepted by Messan
- **Date:** 4 December 2026
- **Proposed by:** Kadidiatou (task KD3, PFE-14)
- **Decider:** Messan (project lead)
- **Data:** `config/crops/ecocrop.yaml`, `docs/data/ecocrop-parameters.md`

## Context

Task KD3 copied the requirements of the four project crops (temperature,
rainfall, soil pH, crop cycle) from four FAO EcoCrop data sheets: maize
2175, sorghum 48747, cassava 1420, cowpea 10835. The crop suitability tool
of team 1 (task A4, sprint 3) reads them.

The data policy of `AGENTS.md` accepts data under CC0, CC BY, CC BY-IGO or
ODbL only (policy from ADR-0005, still a draft). Aissata's review of #46
asked to settle the licence of EcoCrop before the merge.

Checked on 4 December 2026:

- the EcoCrop pages, home and data sheets, state no licence, copyright
  notice, terms of use or citation requirement;
- EcoCrop is not among the examples of FAO statistical databases under
  CC BY 4.0 (FAO Statistical Database Terms of Use, Annex 1); the list is
  given as examples, so this does not prove EcoCrop is excluded, but nothing
  shows it is covered;
- the general FAO terms of use therefore apply. They allow copying,
  printing and downloading for private study, research and teaching, and
  use in non-commercial products or services, if FAO is credited as source
  and copyright holder and FAO's endorsement is not implied. Commercial use,
  resale, translation and adaptation need FAO's prior permission.

These terms are non-commercial: they are not on the list of `AGENTS.md`.

## Decision

1. The EcoCrop data are accepted in the project under the general FAO
   terms of use, as an exception to the data policy of `AGENTS.md`, for the
   school project only (research and teaching, no commercial use).
2. Every use cites FAO EcoCrop as source and copyright holder, with the link
   of the data sheet, as `docs/data/ecocrop-parameters.md` already does.
   No output of the project suggests that FAO endorses it.
3. The exception covers the four records above. Any other EcoCrop record, or
   any other non-commercial source, needs its own decision.
4. Before any commercial use of the project (sale, paid service, use by a
   company outside the school setting), FAO's written permission is asked
   through its licence request form, or the EcoCrop values are replaced by
   an openly licensed source.

## Options considered

| Option | For | Against |
| --- | --- | --- |
| Accept under the FAO terms, school project only (chosen) | Data already checked by team 1; A4 can start in sprint 3 | Exception to the data policy; to revisit if the use becomes commercial |
| Ask FAO for written permission now | No exception needed | Answer time unknown; A4 would wait |
| Replace EcoCrop by another source | Stays inside the policy | No openly licensed source with the same ranges found; values to collect again |

## Consequences

- #46 (KD3) can be merged once this ADR is accepted.
- ENF-11 (licences of third-party components) records EcoCrop as
  "FAO general terms, non-commercial, ADR-0006".
- When ADR-0005 is written, it refers to this exception.
- If the project is reused outside the school, point 4 applies first.

## References

- FAO, Terms and conditions: https://www.fao.org/contact-us/terms/en/
- FAO, Statistical Database Terms of Use: https://www.fao.org/contact-us/terms/db-terms-of-use
- FAO EcoCrop: https://ecocrop.apps.fao.org/ecocrop/srv/en/home
- Review of Aissata on #46 (2 December 2026)
- `docs/data/ecocrop-parameters.md`, limit 5
