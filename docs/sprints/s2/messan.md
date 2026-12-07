# Sprint 2 delivery: Messan

| | |
| --- | --- |
| Team | 3, Markets; platform; consultant for the embedded axis |
| Date | 5 December 2026 (sprint 2 deadline: 3 December, 23:00) |
| Plan | Sprint plan, tab "Sprint 2 · tâches et rendus", tasks M0 to M8 |
| Validation | Issue #60 (Kadidiatou, 4 December) |

## Summary

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| M0 J1 minutes and validation circuit | Done, merged | Minutes in Markdown; `pre-integration` created and protected; validation circuit in `AGENTS.md` | #40, #41, rulesets |
| M1 H-T4 option A | Done, merged | `diagnose_photo` reads and diagnoses a photo imported into Fred: `raw_content` 200; 8.9 s first call, 1.3 s second | `docs/trials/h-t4-option-a.md`, #49 |
| M2 `market_prices` | Done, merged | Monthly prices in XOF/kg, one `SourcedValue` per month; 17 active markets of 18 in zone A | `src/agritech/markets/`, #43 |
| M3 `net_price` | Done after the deadline, merged 5 December | Three selling options, net of losses, storage and transport, in ranges; 10 hand-computed cases found | #72 |
| M4 Model comparison and spending cap | Not delivered | Analysis done (section 5); decision on the gateway to take at the sprint review | Section 5 |
| M5 Tool call log (ENF-13) | Done after the deadline, merged 4 December | One JSON line per MCP tool call on the 5 servers | #65 |
| M6 ADR-0003, local language | Done, merged | French and Fon as a shared capability in `core/`, French as fallback | `docs/adr/0003-langue-locale.md`, #50 |
| M7 Access to Fred | Done | Six members connected, checked in Keycloak | #12, section 4 |
| M8 ADR-0004, embedded axis | Done, merged 5 December | Decision, 8 safety rules, purchase deferred to sprint 3 with reasons | `docs/adr/0004-axe-embarque.md`, #69 |

## 1. M0: J1 minutes and validation circuit

- J1 minutes in Markdown, open points filled (#40).
- `pre-integration` protected: one approval, squash only, CI check required. `main`: one approval, merge commit only, CI check required (#41).
- Jira linked to pull requests by the key in the title.

## 2. M1, M2, M3: diagnosis photo and Markets tools

- **M1** (`docs/trials/h-t4-option-a.md`): a photo imported into the team's resources reaches `diagnose_photo` with the caller's delegated rights; result `cassava_brown_spot`, 0.98; weights checked by SHA-256 (`da24a99f…`). Verdict: passed.
- **M2** (`src/agritech/markets/README.md`): source and products come from the zone profile; explicit errors (ENF-03); about 1 s per call. The plan's "21 markets" was a typing error: 18 in zone A, 17 active.
- **M3** (`docs/data/selling-costs.md`): sell here now, store n months, sell on another market. Every cost is in the zone profile with its source and licence; nothing in the code. Price change for storage from the past years of the same market. Computed in `Decimal`, halves rounded up. Example, 500 kg of maize in Malanville: sell now 57,900 XOF; store 3 months 38,556 to 75,785 XOF; sell in Parakou 64,518 XOF (checked by hand).

## 3. M5, M6, M8: platform and decisions

- **M5**: a FastMCP middleware writes one pure JSON line per call (`timestamp`, `tool`, `inputs`, `duration_ms`, `status`, `error` class only). Only the tool arguments are logged, never headers, token or grant. Closes #55.
- **M6**: resolves the contradiction between J1 decision 8 and deliverable v4.2, from the H-T6 trial (#48).
- **M8**: indoor PX4 drone through `mavlink-mcp`; action tools disabled until the authorisation mechanism is built; option A only with a netted space; purchase deferred (funding to decide with the school's bodies).

## 4. M7: access to Fred

- Keycloak accounts (realm `app`, temporary password) for the four members without one; all six in the Fred team "Agritech".
- Tailscale policy: the five members reach only ports 8088 and 8080 of the instance; the policy's tests check the closed ports on every save.
- Six members connected: the four new accounts have no pending "Update Password" action (checked on 4 December).
- The setup guide for Windows was sent outside the repository: it gives the tailnet address of the instance.

## 5. M4: model comparison and spending cap (not delivered)

What was found, with sources:

- **Fred already computes an estimated cost** per model and per agent ("tokens used multiplied by the configured price of each model", control-plane `kpi` module, commit `c4403b5`).
- **Mistral already offers a monthly spending cap that blocks**: per Workspace, API requests are rejected until the next period (docs.mistral.ai, "Usage and limits"). This meets ENF-07 and CA-12 without a gateway.
- **Fred has one `OPENAI_API_KEY` per pod** (`apps/fred-agents/config/models_catalog.yaml`): two different providers cannot be compared in the same pod. This is the only need a gateway still covers.
- **ADR-0002 is wrong on one point**: LiteLLM's global budget is not enforced without a database ("max_budget fails open", LiteLLM docs, "Budgets, Rate Limits").

Proposal for the sprint review: no gateway while the team stays with Mistral; spending cap set in the Mistral console; comparison of two Mistral models (Small 4 and Medium 3.5) through Fred's `evaluate`; ADR-0002 revised (gateway kept as a fallback for a second provider). A second provider (OpenAI or Kimi) needs an account and credit, and for Kimi a reading of the provider's data policy.

## 6. Reviews given

| Pull request | Author | Verdict |
| --- | --- | --- |
| #35 Embedded brick (MD2) | Mamadou | Approved, merged |
| #37 Validation procedure | Kadidiatou | Approved after one fix (branches start from `pre-integration`) |
| #54 Off-topic photos (F2) | Fatoumata | Approved, merged |

## 7. Do the tasks chain? What could block the next steps

| My result | Who needs it next | State | Action |
| --- | --- | --- | --- |
| M1 option A | F3, Fatoumata (#63) | Unblocked; the instance trial runs with the diagnosis server started from her branch | After her trial, restart the server from `pre-integration` |
| M2, M3 Markets tools | Markets agent (EF-22, sprint 3) | **Risk**: `find_market` does not find "Malanville", WFP writes "Malanville (CBM)"; transport cost only for maize, regional average | Sprint 3 task: market name matching; look for a Benin transport source |
| M5 tool call log | CA-12 (sprint 3) | Per-call log done; the per-question log with cost belongs to the agents | Use Fred's estimated cost per agent; update the UML class `ToolCallLog` |
| M6 ADR-0003 | Language capability (sprint 3); deliverable | ENF-04 and the out of scope list not yet changed in the deliverable | Carry into the next version of the deliverable |
| M7 access | Every member | Done | Check Kelyan's address: Keycloak and the Tailscale policy use two different e-mails |
| M8 ADR-0004 | MD tasks, purchase (sprint 3); #62 drone server | The hardware section still says "Proposed: option A" while the decision makes A or B a sprint 3 choice | Mamadou to reword; review #62 against safety rules 1 and 3 |
| M4 not delivered | Every agent (sprint 3) | Not blocking: agents run on Mistral Small by default. **ENF-07 has no cap yet** | Set the Mistral Workspace cap now; decide on the gateway at the review |

Decisions waiting for me:

- #46 (KD3): EcoCrop licence (FAO, non-commercial) against ENF-11; it blocks team 1 (A4, sprint 3).
- #62: simulated drone server in Fred's catalog (draft).
- #68: Kadidiatou's delivery sheet.
- #61: `pre-integration` to `main`, at the sprint review.

## 8. Limits

- The shared instance runs on one personal computer.
- Accepted risk unchanged: the Keycloak admin password is the default value.
- `fred-agents-preparation-worker` restarted 9 times in 13 days; fluent-bit gets a 401 from OpenSearch. Not investigated.
- FastMCP sends the exception message of a failing tool back to the client (`mask_error_details` not set): to handle in sprint 3.

## Cross-validation

| Reviewer | Verdict | Date |
| --- | --- | --- |
| | | |
