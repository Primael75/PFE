# ADR-0002 - Language-model gateway, providers, spending cap and coordinator

- **Status:** proposed; to be accepted by the team at the review
- **Date:** 23 November 2026
- **Revised:** 18 December 2026 (see "Revision")
- **Deciders:** project team (team 1 Sowing, team 2 Diagnosis, team 3 Markets)

## Revision

Revised in place on 18 December 2026: this ADR was still proposed, not
accepted. What changed, and why:

- **Fred v3.21.0.** The facts about Fred were read again at the version now
  pinned; those on cost and model selection are corrected.
- **No gateway for now.** The team stays on one provider, Mistral, which Fred
  reaches directly. LiteLLM Proxy becomes the fallback.
- **LiteLLM's budget corrected.** The first version called a global budget in
  its configuration "the simpler start". Without a database, LiteLLM does not
  enforce it.
- **Spending cap open.** The Mistral key is lent by a third party; only its
  owner can set a cap.
- **Models compared.** GPT-5 mini is dropped (it needed a second key), and
  Mistral Medium 3.5 is ruled out (deprecated by Mistral). Mistral Small 4 is
  compared with Mistral Large 4.
- **New:** a procedure to add a model.

**Deviation from the sprint 3 plan.** The plan asked for our own measurements
before choosing the model. The choice is made first from cited public
sources, because the axis agents are not in the pod yet; our measurements
will confirm or change it.

## Context

ADR-0001 builds the platform on Fred and leaves three choices open: the
language-model provider, the spending cap (ENF-07) and the form of the
coordinator agent (EF-03).

Fred is pinned at **v3.21.0** (tags `code/v3.21.0` and `chart/v3.21.0`,
commit `e97627ac36cbda4b65025ca55ce20be7f499203b`, branch `swift`). The facts
below were read at this commit, in the files given.

- **Providers.** Seven: anthropic, azure-apim, azure-openai, ollama, openai,
  vertex-ai, vertex-ai-model-garden (`fred_core/model/models.py`). With
  `provider: openai`, any OpenAI-compatible endpoint can be used through
  `settings.base_url`; the shipped catalog reaches Mistral this way.
- **One OpenAI-compatible key per pod.** Every `provider: openai` profile
  reads the same `OPENAI_API_KEY`; the catalog asks for separate pods for
  distinct keys (`apps/fred-agents/config/models_catalog.yaml`).
- **Estimated cost, always 0.** Fred estimates a cost per model and shows it
  in euros, but every rate ships at 0 (`fred_core/kpi/model_impact_factors.yaml`).
  It cannot track spending. The table is part of Fred's package: filling it
  would mean modifying Fred.
- **Token usage.** Each answer carries `token_usage` and `model_name`, and
  each turn emits a KPI with its input and output tokens, exposed to
  Prometheus (`fred_runtime/app/agent_app.py`).
- **Model selection is never based on the question.** The first of these that
  is set wins (`fred_sdk/contracts/context.py`):
  1. `agent_profile_overrides` in the pod's models catalog, per agent;
  2. the user's choice for the conversation;
  3. the agent's recommended model;
  4. the team's default model;
  5. the pod's default model.

  A platform-wide model set by an administrator outranks them all. The user
  can only choose among the models enabled for the team. Fred removed the
  team-level `agent_profile_overrides`
  (`docs/swift/ops/migrations/chat-model-and-reasoning-picker.md`); the one of
  the pod's catalog remains.
- **Reasoning follows the model**, not the agent. A newly allowed model
  arrives with reasoning on by default for teams (same migration note).
- **Vision.** The model sees images only if its profile declares
  `supports_vision`; the default is `false`
  (`docs/swift/ops/releases/v3.21.0/migration.md`).
- **Coordinator.** A Deep agent has a single sub-agent, a clone of itself: it
  cannot hold the Sowing, Diagnosis and Markets agents
  (`fred_runtime/deep/deep_runtime.py`). A Graph agent routes explicitly
  between nodes, and a node can call another agent with
  `context.invoke_agent`, **only within the same pod**
  (`docs/swift/design/RUNTIME-EXECUTION-CONTRACT.md`). A higher-level
  `TeamAgent` exists in the SDK, but no Fred application uses it.
- **Model choice not propagated.** An agent called by another keeps its own
  model; it does not receive the model chosen by the user (same migration
  note).

## Decision

1. **No model gateway while the team stays on one provider, Mistral.** Fred
   declares Mistral directly (`provider: openai`, Mistral's `base_url`).
   **LiteLLM Proxy is kept as the fallback** (MIT licence, except its
   `enterprise/` folder, which we do not use), deployed when a second
   OpenAI-compatible provider is needed. It then needs its own PostgreSQL
   database: without one, no budget is enforced.
2. **Default model of the agents: Mistral Small 4, provisionally, on cost.**
   It is the cheapest of the models compared and accepts images, but it is
   **much weaker on tool use** than Mistral Medium 3.5, especially with
   reasoning off. Figures and sources are in
   `docs/trials/adr-0002-comparaison-modeles.md`. The comparison of point 6
   validates this choice or changes it.
3. **Spending cap (ENF-07): blocked while the key is lent** (P5). No amount is
   set here.
   - **To unblock it:** ask the key's owner for a spending limit on this key
     alone, which Mistral's Admin Panel allows; calls then fail with HTTP 402
     once the limit is reached. Otherwise, a team key with its own monthly
     limit.
   - **Mitigations in place:** reasoning is off by default for the Agritech
     team (checked by Messan on 18 December 2026). Small 4 is the pod's
     default profile, and the pod exposes its token usage per turn to
     Prometheus (both in PR #90, under review).
   - **They limit or show spending; none of them stops it.**
4. **Coordinator: a Graph agent with an explicit routing node.** It routes
   each request to the Sowing, Diagnosis or Markets agent and calls several
   of them when a question crosses axes. `TeamAgent` is kept as an option
   once Fred uses it in a real application.
5. **One Agritech pod** hosts the coordinator and the three axis agents, since
   an agent can only call agents of its own pod. Implemented in PR #90 (task
   M9), under review, with a markets test agent.
6. **Comparison protocol.** Two models of the same provider, with the same key
   and in the same pod: Small 4, with reasoning off then on, and Mistral
   Large 4. The 10 reference questions marked `"set": "comparison"` are asked
   3 times per configuration through `POST /agritech/agents/v2/agents/evaluate`,
   each axis agent being called directly, not through the coordinator, which
   does not pass on the model choice. Cost = token usage x Mistral's official
   price. The full protocol is in `docs/trials/adr-0002-comparaison-modeles.md`.
7. **Adding a model** follows the procedure below.

## Procedure to add a model

1. Add its profile to the pod's `models_catalog.yaml`, in
   `deploy/k3d/values.yaml` under `extraConfigFiles` (file added by PR #90).
   Pin a version rather than a `-latest` alias, and declare `supports_vision`
   only if the provider's model page lists image input.
2. Redeploy the pod, from fred-deployment-factory:
   `make k3d-app DIR=~/projet/PFE`.
3. In Fred, allow the model on the platform (Admin, Features, Models), then
   enable it for the team (team settings, Models).
4. **Switch reasoning off by default** for this model in the team settings: it
   arrives switched on. Exception: a model that always reasons. Fred turns
   reasoning off by removing `reasoning_effort` from the call, and Large 4
   then uses `high`. For Large 4, set `reasoning_effort: low` in the profile
   and leave reasoning on.
5. To make it the **team's default model**, every pod the team uses must
   offer it, with the same profile ID and the same model.

**Which providers fit in the same pod.** Another OpenAI-compatible provider
shares `OPENAI_API_KEY` with Mistral: it needs a second pod or the LiteLLM
fallback. The other provider types have their own credentials
(`fred_core/model/factory.py`) and can sit beside Mistral:

| Provider | Credentials read |
| --- | --- |
| `openai` | `OPENAI_API_KEY` (shared by all its profiles) |
| `anthropic` | `ANTHROPIC_API_KEY`, or `ANTHROPIC_AUTH_TOKEN` |
| `azure-openai` | `AZURE_OPENAI_API_KEY` |
| `azure-apim` | `AZURE_APIM_SUBSCRIPTION_KEY` and `AZURE_AD_CLIENT_SECRET` |
| `vertex-ai`, `vertex-ai-model-garden` | Google Cloud credentials, no API key variable |
| `ollama` | none |

## Options considered

| Option | Decision | Reason |
| --- | --- | --- |
| Providers declared directly in Fred, no gateway | Chosen while on one provider | One service less; the one-key limit does not matter with a single provider |
| LiteLLM Proxy | Kept as fallback, deployed with a second OpenAI-compatible provider | MIT; OpenAI-compatible; budgets and spend per key, with a PostgreSQL database; most used of the candidates |
| Portkey AI Gateway (MIT), Bifrost (Apache-2.0), TensorZero (Apache-2.0) | Not retained | Compatible licences; less known by the team than LiteLLM |
| RouteLLM (routing by question difficulty) | Rejected | Inactive since 2024; adds an unknown |
| OpenRouter (hosted service) | Rejected | External service with its own terms and fees; data routed to third-party providers |
| Mistral Small 4 as default model | Chosen, provisionally | Cheapest of the models compared; accepts images; weaker on tool use |
| Mistral Large 4 as default model | To be compared | Dearer than Small 4; always reasons; no score found on the benchmarks used |
| Mistral Medium 3.5 as default model | Rejected | Deprecated on 31 October 2026, retired on 30 April 2027; dearer than Large 4 |
| GPT-5 mini as comparison model | Dropped | Needs a second key, so a second pod or a gateway |
| Deep agent as coordinator | Rejected | Single sub-agent, a clone of itself |
| TeamAgent as coordinator | Postponed | Not used by any Fred application at the pinned version |
| Graph agent with routing node | Chosen | Explicit and testable routing; calls other agents of the pod |

## Consequences

- **Positive:** one service less to run; a new Mistral model is a change of
  configuration; a coordinator whose routing can be tested node by node.
- **Negative and risks:**
  - **ENF-07 is not met** while the key is lent: nothing stops the spending.
  - **The cost mitigation lowers quality.** On tau2-Bench Telecom (tool use),
    Small 4 scores 41.2% with reasoning and 18.4% without (Artificial
    Analysis). Only our comparison will show the effect on our questions.
  - **The model choice rests on public benchmarks** until then. They measure
    neither our questions, nor our tools, nor French.
  - **Token usage is probably undercounted** once the coordinator exists: the
    tokens of an agent called through `invoke_agent` do not seem to be added
    to the caller's total nor emitted as a turn of their own (read in the
    code, not tested). This weakens the Prometheus mitigation.
  - **No cost in Fred:** it is computed by hand from the tokens and Mistral's
    prices, or read in Mistral's console by the key's owner.
  - **The pod's catalog uses a deprecated model** until the follow-up below.
    After 30 April 2027, calls to Medium 3.5 either fail or are answered by
    its replacement, at the replacement's price.
  - The agents called by the coordinator do not follow the user's model
    choice.

## To do

- Ask the key's owner for a spending limit on the key (P5).
- After PR #90 is merged: replace the Medium 3.5 profile by Large 4 in the
  pod's catalog, with `supports_vision: true` (from Mistral's model page) and
  `reasoning_effort: low`.
- Run our comparison once the axis agents are in the pod (after M10 and the
  other axes' agents), then confirm or change the default model.
- Test whether the tokens of a called agent are counted, with the first
  version of the coordinator.

## To check before signing

- Mistral prices: read again on the official page on the day of signing, and
  compare with `docs/trials/adr-0002-comparaison-modeles.md`.
- Access of the lent key to Mistral Large 4: not verified yet.

If LiteLLM is deployed one day, still to test: tool calls and token usage
through the gateway in streaming mode, and the `reasoning_effort` parameter.

## References

- Fred (Thales), ThalesGroup/fred at commit `e97627a` (v3.21.0), Apache-2.0
  licence.
- PR #90 (task M9): the Agritech agent pod, for decision 5.
- Comparison of the models, with the source of each figure:
  `docs/trials/adr-0002-comparaison-modeles.md`.
- Web pages, read on 18 December 2026:
  - Mistral, API pricing: <https://docs.mistral.ai/inference/pricing>
  - Mistral, models, deprecations and retirements:
    <https://docs.mistral.ai/models>
  - Mistral, model page of Large 4:
    <https://docs.mistral.ai/models/mistral-large-4-0>
  - Mistral, model lifecycle policy:
    <https://docs.mistral.ai/inference/model-lifecycle>
  - Mistral, reasoning effort of Large 4:
    <https://docs.mistral.ai/resources/release-notes/2026-10-29-mistral-large-4-reasoning-effort-update>
  - Mistral, spending limits:
    <https://docs.mistral.ai/admin/billing-usage/limits>
  - Artificial Analysis, Medium 3.5 against Small 4:
    <https://artificialanalysis.ai/models/comparisons/mistral-medium-3-5-vs-mistral-small-4>
  - LiteLLM, budgets ("Budgets need a database"):
    <https://docs.litellm.ai/docs/proxy/budgets>
  - LiteLLM, proxy budget ("Without a database the proxy logs a warning at
    startup and serves requests past `max_budget`"):
    <https://docs.litellm.ai/docs/proxy/proxy_budget>
- LiteLLM, BerriAI/litellm, MIT licence (`enterprise/` excluded).
- ADR-0001; PFE deliverable no. 1 v4.0 (EF-03, ENF-02, ENF-07).
- H-T4 trial: `docs/trials/ht4-photo-tool.md`.
