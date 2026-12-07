# Sprint 2 delivery: Kadidiatou

| | |
| --- | --- |
| Axis | Project management, across the three axes and the embedded axis |
| Role | Manager: Jira, validation procedure, review and verdict of every pull request, sprint gate; technical task KD3 (EcoCrop requirements for team 1) |
| Date | 4 December 2026 |
| Scope | Tasks KD1 to KD5 (PFE-12 to PFE-16) |
| Pull requests and issues | #37 validation procedure (KD2), merged; #46 EcoCrop requirements (KD3), waiting for Messan; issues #55 to #59 (KD4); issue #60 and pull request #61 (KD5) |

## Summary

Status as read on GitHub and Jira on 4 December 2026.

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| KD1: Jira project and sprint 2 tickets | Validated | 31 tickets, one per task, each with its owner and due date; five-step workflow; Jira key in every pull request title | Jira project PFE |
| KD2: pull request validation procedure | Validated, merged 4 December | One circuit and one grid for every pull request: entry conditions, finished MCP tool checklist, verdict format | `docs/process/validation.md`, #37 |
| KD3: EcoCrop requirements of maize, sorghum, cassava and cowpea | Reviewed by Aissata; waiting for Messan (ADR-0006, then merge) | 56 values with their source, a machine-readable copy and a test; two problems for A4 found before sprint 3 | `config/crops/ecocrop.yaml`, `docs/data/ecocrop-parameters.md`, `docs/adr/0006-ecocrop-licence.md`, #46 |
| KD4: review of the brick READMEs and data sheets | Validated | 7 bricks read, 5 READMEs out of date, one issue each with its owner; 4 data sheets complete | #55 to #59 |
| KD5: verdict of every task, pull request to `main` | Done; waiting for Messan's approval of #61 | One verdict with evidence per task; tests redone on every branch | issue #60, #61 |

## 1. Jira (KD1)

- Project PFE AgriTech, one ticket per task of the sprint 2 plan (31
  tickets), with owner and due date, grouped by axis.
- Workflow in five steps: Nouveau, À faire, En cours, En validation,
  Validé. A ticket reaches Validé only after the verdict of its pull
  request.
- GitHub linked to Jira: the key `PFE-xx` in a pull request title shows the
  pull request in the ticket. Titles fixed where the key was missing.

## 2. Validation procedure (KD2)

- `docs/process/validation.md`: the circuit task branch, then
  `pre-integration` (squash, approved by Kadidiatou), then `main` (merge
  commit, approved by Messan at the end of the sprint).
- Entry conditions checked before any review: target, one task, branch
  name, title, description, `make check`.
- Checklist A: the seven points of a finished MCP tool. Verdict format:
  table of checks with evidence, then the corrections required.
- Approved by Primaël; his one point (branch from `pre-integration`, not
  `main`) fixed before the merge.

## 3. EcoCrop requirements (KD3)

- For each crop, temperature, rainfall and soil pH (absolute and optimal
  ranges) and crop cycle, from the FAO EcoCrop data sheets 2175 (maize),
  48747 (sorghum), 1420 (cassava) and 10835 (cowpea): 56 values.
- `config/crops/ecocrop.yaml` is read by the crop suitability tool (A4,
  sprint 3); `docs/data/ecocrop-parameters.md` gives the source of every
  value; `tests/config/test_ecocrop.py` checks the four crops, the order of
  every range and the citation of every record.
- Aissata re-read the 56 values on the EcoCrop sheets: all identical.
- Two problems for A4 found and settled with team 1 before sprint 3:
  - sorghum rainfall: the 700 mm maximum of record 48747 is below 1,214 of
    the 1,215 zone A commune-years (CHIRPS, Aissata's check); team 1 takes
    the rainfall of record 1982 for now;
  - pH: two sources in the project; this file becomes the single one.
- Licence: EcoCrop states none, so the general FAO terms apply (use for
  research, teaching and non-commercial purposes, citing FAO). The project
  is non-commercial: ADR-0006 adds these terms to the data policy of
  `AGENTS.md`, for Messan to accept.

## 4. Review of the READMEs (KD4)

- The 7 bricks of `src/agritech/` (`example` aside, it is the template)
  have a README with Purpose, Owner, Provides and Status.
- 5 Status or Provides sections describe sprint 1: core, agents,
  diagnosis, markets, embedded. One issue each, with its owner: #55 to #59.
- The 4 data sheets of `docs/data/` give source, licence and date.

## 5. Sprint gate (KD5)

- Every pull request of the sprint read against the line of its task in
  the plan, then merged locally with `pre-integration` and tested again
  (`pytest`, `ruff check`, `ruff format --check`).
- Validated and merged into `pre-integration`: #34 (MD1), #35 (MD2), #36
  (MD3), #37 (KD2), #38 (A1), #40 and #41 (M0), #42 (F1), #43 (M2), #44
  (Livrable 2), #45 (MD4), #48 (K5), #49 (M1), #50 (M6), #51 (K1), #52
  (K4), #53 (Mamadou's delivery sheet).
- To correct: #39 (K3, two reviews, after Aissata's), #62 (outside the
  plan, action tools against ADR-0004).
- Fixed: #47 went from `pre-integration` to `main` and held none of F2's
  commits; replaced by #54 from Fatoumata's branch. #33 closed, replaced by
  the JSON Lines format of K1.
- Settled with evidence: the "21 active markets" of M2 came from the plan;
  the data sheet of the repository gives 18 markets in zone A, 17 active,
  as the tool answers.
- After the merges of 4 December (before K4 and K5): 145 tests passed, 3
  skipped, ruff clean.
- Issue #60 "Validation sprint 2": one table and one comment of evidence
  per task (31). Pull request #61 `pre-integration` to `main` opened for
  Messan.
- Jira: every validated ticket moved to Validé; every task not finished has
  a written note.

## 6. Decisions

- **Same grid for every pull request**, whoever wrote it, mine included.
- **A draft whose content is complete is approved**, then merged once
  marked ready (K4, K5).
- **A verdict is never given without a test redone by the validator**:
  #62 is not validated because its server code is outside the repository.
- **"Messan" in the plan is Primaël**: decisions and merges to `main` go to
  him.

## 7. Limits

- KD3 is not merged yet: it waits for Messan's acceptance of ADR-0006.
- I cannot approve a pull request opened from my account (#54, F2): it
  waits for Primaël.
- Some verdicts came after the deadline, because several pull requests were
  opened or fixed on 3 and 4 December.
- 7 tasks were not delivered (M3, M4, M5, A2, F3, F4, K2) and 4 delivery
  sheets are missing; the sprint gate records them, it cannot deliver them.

## 8. Carried over

| Item | Why | Next step |
| --- | --- | --- |
| KD3 merge (PFE-14) | ADR-0006 to accept | Messan accepts the ADR, approves and merges #46 |
| F2 merge (PFE-30) | #54 opened from my account | Primaël approves and merges #54 |
| Merge to `main` | End of the sprint | Primaël approves #61 with a merge commit |
| README issues #55 to #59 | Found in KD4 | Each owner fixes their README in sprint 3 |

## 9. Next (sprint 3)

1. Validate the sprint 3 pull requests with the same procedure.
2. Follow the 7 tasks carried over from sprint 2 in Jira.
3. Close the five README issues with their owners.

## Cross-validation

| Reviewer | Verdict | Date |
| --- | --- | --- |
| Primaël | KD2 (#37) approved, one point fixed | 2 and 4 December 2026 |
| Aissata | KD3 (#46) reviewed: 56 values checked, three points answered | 2 December 2026 |
