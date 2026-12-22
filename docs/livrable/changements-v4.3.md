# Deliverable v4.3: changes to prepare

Task KD8 (PFE-63), sprint 3. Owner: Kadidiatou. Validator: Messan.

**Goal.** The deliverable must no longer contradict the decisions of the team
(point raised at the sprint 1 evaluation). This file lists, for each accepted
decision since v4.2, the section to change, the text before, the text after and
the source decision. The deliverable itself stays outside the repository.

**How to read the "Text before" column.** The text of v4.2 is not in the
repository. The column quotes it only where an ADR, the J1 review or the
traceability file quotes it. Where no quote exists, the cell says so: the
owner of the deliverable completes it from the v4.2 file before sending v4.3.
Every "Text after" is a proposal taken from the source decision, to be read
before it goes into the deliverable.

## 1. Changes

| # | Section | Text before (v4.2) | Text after (proposed for v4.3) | Source |
| --- | --- | --- | --- | --- |
| 1 | ENF-04, language | "French simple" | "French simple, and Fon (text and voice) through the shared language capability; French remains available in every case" | ADR-0003 ("Requirements changed"); J1, decision 8 |
| 2 | 3.4, out of scope: languages | "languages other than French; voice or WhatsApp channel" | "languages other than French and Fon; WhatsApp channel; Fon to French translation (not tested)" | ADR-0003 ("Requirements changed") |
| 3 | ENF-11, third-party services | Unchanged | Add that it applies to gbetche (French to Fon): its conditions of use must be found or obtained in writing before the pilot, and the French fallback is mandatory | ADR-0003 ("Requirements changed", "Consequences") |
| 4 | 3.4, out of scope: drone | "outdoor drone, spraying of products, and any physical action without explicit authorisation" | In scope: an indoor drone flying over a model, water only, no product, driven by an agent through MCP, every physical action approved by a named person. Out of scope: outdoor flight, any product other than water, any physical action without explicit approval of a named person | ADR-0004, decisions 2 and 3 |
| 5 | 4.2, axis 4 (embedded): requirements | Only the objective OS-7, no functional requirement | Add functional requirements: read the state of the drone (read-only by default); propose an action; execute it only after the explicit approval of a named person, once, with a journal; keep the drone inside a flying volume | Traceability gap 6; ADR-0004 (safety rules); MD6 trial `docs/trials/embedded-approval.md` |
| 6 | Resources and risks: drone | Not quoted in the repository | State that no drone is bought until the funding is decided: the axis stays in simulation (PX4 SITL), and a real flight is not part of the demonstration | ADR-0004, section "Purchase" (MD7) |
| 7 | EF-07, interface | One Fred application per axis (ADR-0001, decision 5) | The team's own interface for the cooperatives' technicians; Fred runs in the background (agents, MCP tools, documents). An ADR that replaces decision 5 of ADR-0001 is still to be written | J1, decision 1; traceability gap 2 |
| 8 | EF-15, diagnosis | Cassava and maize | The four crops of CCMT, 22 classes; CA-05 is measured on the 22 classes; plant health sheets for the four crops | J1, decision 7; traceability gap 3 |
| 9 | EF-17 and CA-05, other countries | EF-17 "indispensable" (v4.1 wording, see the traceability file); CA-05 contains "the results of the two other countries are reported" | EF-17 out of scope as first decided (J1, decision 3), then H-B back in a reduced form: one country outside Ghana (Tanzania, Maize Imagery Dataset, 2024, CC BY 4.0), two common classes (healthy, maize streak virus), threshold 80 % balanced accuracy proposed, to be confirmed; measured in sprint 4. iCassava stays dropped. CA-05 is reworded for one other country | J1, decision 3 and its amendment (F4); `docs/trials/h-b-plan-analyse.md` |
| 10 | EF-21, markets | Sales limited to the markets of the zone profile | The profile of a zone may list markets outside the zone: zone A, then the other zones of Benin (same WFP file), then the sub-region if time allows | J1, decision 2; traceability gap 8 |
| 11 | Zones | Not quoted in the repository | Zone A: four departments (Alibori, Atakora, Borgou, Donga), communes north of 8.7 degrees N, a single rainy season; Collines excluded. Zone B: Niger, to test that a new zone is added by its profile only (H-G) | J1, decisions 5 and 6 |
| 12 | EF-10 and EF-12, identifiers | `zone-a.yaml` cites EF-10 for the crop identifiers | Cite EF-10 for `cycle_days` only, and EF-12 for the list of crops | Traceability gap 5 |
| 13 | H-T1, onset rule | Not quoted in the repository | The onset rule is implemented in `sowing/onset.py` without xclim; H-T1 is judged on 10 hand-counted cases | J1, decision 4 |
| 14 | Data and licences | Policy of the repository: CC0, CC BY, CC BY-IGO and ODbL only | Add the general FAO terms of use for non-commercial use (EcoCrop, FAO publications), with FAO credited and no implied endorsement | ADR-0006 (accepted 5 December 2026) |
| 15 | References to the deliverable | The repository cites "deliverable v4.0" | Cite the current version in every new document; accepted ADRs are not rewritten | Traceability gap 7 |

## 2. Decisions not carried into v4.3

| Decision | Status on 22 December 2026 | Why it is not carried |
| --- | --- | --- |
| ADR-0002 revision (single provider, models, spending cap) | Proposed, not accepted (PR #91, task M4, PFE-21) | Carry it once the ADR is accepted and the spending cap is in place (ENF-07 and CA-12 stay open) |
| ADR-0005 (data policy) | Draft (quoted by ADR-0006) | Carry it once accepted |

## 3. Before sending

1. Complete the "Text before" cells that say "not quoted" from the v4.2 file.
2. Read the "Text after" cells against each source decision.
3. Send v4.3 to Messan with this file. "Fait quand" of KD8 asks for one line
   per accepted decision since v4.2 and the transmission of the version.
