# ADR-0002 - Language-model gateway, providers, spending cap and coordinator

- **Status:** accepted
- **Date:** 23 November 2026
- **Revised:** 18 December 2026 and 24 December 2026 (see "Revision")
- **Accepted:** 24 December 2026
- **Deciders:** the whole project team (team 1 Sowing, team 2 Diagnosis,
  team 3 Markets)

## Revision

### 24 December 2026

Revised in place before acceptance, then accepted by the whole team on the
same day. What changed, and why:

- **Default model: DeepSeek V4.1 Flash on Ollama Cloud**, replacing Mistral
  Small 4, from a bench of the Markets agent (decision 2). Qwen3.5 4B, run
  locally, is for development only. Mistral Medium 3.5 stays out.
- **Two providers in one pod, still no gateway.** Fred's `ollama` provider
  does not use `OPENAI_API_KEY`, so it sits beside Mistral (decision 1).
- **Mistral out of included usage.** On 23 December 2026 Mistral answered
  HTTP 402 (see "Context").
- **Spending cap.** Prepaid credits on the Ollama account; ENF-07 is still
  not met (decision 3).
- **Data sent to a hosted model.** Why Ollama Cloud is accepted when
  OpenRouter was rejected, and the rule: no personal data (decision 8).
- **Correction.** An agent called through `invoke_agent` does not keep its
  recommended model (see "Context").
- **Decision 6** was not run as planned; how the bench differs is in
  `docs/trials/adr-0002-comparaison-modeles.md`.

### 18 December 2026

Revised in place: this ADR was still proposed, not accepted. What changed,
and why:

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
- **Model choice not propagated.** An agent called through
  `context.invoke_agent` loses the user's choice, **its own recommended
  model** and the team's default. The pod's invoker starts the child with
  no agent instance and no instance tuning (`LocalRegistryAgentInvoker`
  and `_iterate_runtime_event_payloads`, `fred_runtime/app/agent_app.py`),
  and the context passed on has no model field (`PortableContext`,
  `fred_sdk/contracts/context.py`). The child runs on the pod catalog's
  override for its agent id if there is one, else the platform-wide model,
  else the pod's default model. The first version of this ADR said that a
  called agent keeps its own model, which is wrong.
- **Ollama provider.** Fred's `ollama` provider builds the model from its
  `base_url` and reads no credential (`fred_core/model/factory.py`). The
  pod reaches the cluster host's Ollama, which runs a `-cloud` model on
  Ollama Cloud with the host's own sign-in.
- **Mistral out of included usage.** On 23 December 2026, Mistral answered
  HTTP 402: the included usage of the key was exhausted, until its reset
  on 1 January. Fred's document embeddings still use Mistral, so
  knowledge-flow-backend does not start, and Fred's document search is
  down with it.

## Decision

1. **No model gateway.** Fred declares each provider directly. Two sit in
   the Agritech pod: Ollama (`provider: ollama`, the cluster host's Ollama,
   no credential in Fred) and Mistral (`provider: openai`, Mistral's
   `base_url`, `OPENAI_API_KEY`). They do not share a credential, so they
   need neither a second pod nor a gateway.
   **LiteLLM Proxy is kept as the fallback** (MIT licence, except its
   `enterprise/` folder, which we do not use), deployed when a second
   OpenAI-compatible provider is needed. It then needs its own PostgreSQL
   database: without one, no budget is enforced.
2. **Default model of the agents: DeepSeek V4.1 Flash on Ollama Cloud**
   (profile `chat.cloud.deepseek`, model `deepseek-v4.1-flash:1214-cloud`),
   **replacing Mistral Small 4**. On the Markets agent it answered 20 of 20
   reference questions right, invented no figure, answered the 5 trap pages
   and the 5 new French questions right, with a 95th percentile of 4.2 s,
   for 0.0585 USD for 30 requests at off-peak prices. **Only the Markets
   agent was benched:** Sowing and Diagnosis are not. Figures, sources and
   limits are in `docs/trials/adr-0002-comparaison-modeles.md`, "Results".
   - **Qwen3.5 4B, local** (`chat.local.qwen`): development only. 9 of 20
     right, page prices given as WFP prices on 2 trap pages, 95th
     percentile 42.3 s.
   - **Mistral Medium 3.5 stays out**, although it answered 20 of 20: Mistral
     retires it on 30 April 2027.
   - **Mistral Small 4** stays in the pod's catalog, no longer the default:
     11 of 20 right, one invented figure.
   - **Mistral Large 4** was not compared.
   - **No vision.** The profile declares `supports_vision: false`. The
     Diagnosis agent (PR #96, under review) passes the photo's document uid
     to `diagnose_photo` and does not ask the model to look at the image;
     Fred lists the attachments with their uid on every turn, whatever
     `supports_vision` says (`fred_runtime/react/react_prompting.py`). Read
     in the code, not tested.
3. **Spending cap (ENF-07): not met.** No amount is set here.
   - **Ollama Cloud:** prepaid credits on the Ollama account, with automatic
     top-up confirmed off. This bounds spending by the balance bought, but
     it is not a cap: no monthly amount, no gateway enforcing it, and
     Ollama's pages do not say whether requests are refused at zero balance.
   - **Mistral:** the key is lent (P5) and the team has set no limit on it.
     The HTTP 402 of 23 December came from the key's included usage, not
     from a cap of ours. To set one: ask the key's owner for a spending
     limit on this key alone, which Mistral's Admin Panel allows, or use a
     team key with its own monthly limit.
   - **Mitigations in place:** reasoning is off in the Ollama profiles
     (`reasoning: false`) and by default for the Agritech team on Mistral
     (checked by Messan on 18 December 2026); the pod exposes its token
     usage per turn to Prometheus.
   - **They limit or show spending; none of them is a cap the team sets
     and enforces.**
4. **Coordinator: a Graph agent with an explicit routing node.** It routes
   each request to the Sowing, Diagnosis or Markets agent and calls several
   of them when a question crosses axes. `TeamAgent` is kept as an option
   once Fred uses it in a real application.
5. **One Agritech pod** hosts the coordinator and the three axis agents, since
   an agent can only call agents of its own pod. Implemented in PR #90 (task
   M9), under review, with a markets test agent.
6. **Comparison protocol: planned, not run.** The default model rests on the
   Markets bench instead; how it differs from this protocol is in
   `docs/trials/adr-0002-comparaison-modeles.md`, "Results". The planned
   protocol: two models of the same provider, with the same key
   and in the same pod: Small 4, with reasoning off then on, and Mistral
   Large 4. The 10 reference questions marked `"set": "comparison"` are asked
   3 times per configuration through `POST /agritech/agents/v2/agents/evaluate`,
   each axis agent being called directly, not through the coordinator, which
   does not pass on the model choice. Cost = token usage x Mistral's official
   price. The full protocol is in `docs/trials/adr-0002-comparaison-modeles.md`.
7. **Adding a model** follows the procedure below.
8. **No personal data is sent to a hosted model.** The questions sent to
   Ollama Cloud leave the machine. Ollama Cloud is accepted where OpenRouter
   was rejected because one company answers for the data, under stated
   terms. Ollama says that it does not log or store prompts and responses,
   that it never trains on them (zero data retention), and that it requires
   the same of the partners that host open models (NVIDIA Cloud Providers).
   OpenRouter routes each request to one of many third-party providers,
   each with its own terms. The data still leaves for third parties: Ollama
   hosts primarily in the United States, may route to Europe, and uses
   partners. Hence the rule, which also applies to Mistral.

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
5. A cloud model of Ollama (a `-cloud` tag) needs the cluster host's Ollama
   to be signed in to the Ollama account; set no `num_ctx`, which a cloud
   model ignores.
6. To make it the **team's default model**, every pod the team uses must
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
| Ollama Cloud, through the host's Ollama | Chosen | No logging, no training, zero data retention, also required of its partners; no credential in Fred; paid per token |
| DeepSeek V4.1 Flash as default model | Chosen | Markets bench: 20/20, no invented figure, 95th percentile 4.2 s, about 0.002 USD per question off-peak |
| Qwen3.5 4B, local | Development only | Markets bench: 9/20, 2 invented figures, 95th percentile 42.3 s |
| Mistral Small 4 as default model | Replaced, kept in the catalog | Markets bench: 11/20, 1 invented figure |
| Mistral Large 4 as default model | Not compared | Dearer than Small 4; always reasons; no score found on the benchmarks used |
| Mistral Medium 3.5 as default model | Rejected | Deprecated on 31 October 2026, retired on 30 April 2027; dearer than Large 4 |
| GPT-5 mini as comparison model | Dropped | Needs a second key, so a second pod or a gateway |
| Deep agent as coordinator | Rejected | Single sub-agent, a clone of itself |
| TeamAgent as coordinator | Postponed | Not used by any Fred application at the pinned version |
| Graph agent with routing node | Chosen | Explicit and testable routing; calls other agents of the pod |

## Consequences

- **Positive:** one service less to run; a new model of Mistral or Ollama
  is a change of configuration; a coordinator whose routing can be tested
  node by node.
- **Negative and risks:**
  - **ENF-07 is not met:** prepaid credits bound the Ollama spending, but no
    cap is set and enforced, and nothing limits the Mistral key.
  - **The model choice rests on the Markets agent alone.** All 30 answers
    of the 24 December DeepSeek bench were judged by Claude Code; Fatoumata
    Diarra also reviewed the 5 new questions, in French, on 24 December
    2026. Sowing and Diagnosis may behave differently.
  - **The questions leave the machine**, for the United States or Europe;
    only the rule of decision 8 keeps personal data out.
  - **Fred's document search is down** while Mistral refuses calls
    (HTTP 402 until 1 January): knowledge-flow-backend needs Mistral for
    its embeddings. The Diagnosis agent's plant health sheets depend on it.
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
    choice nor their own recommended model: they run on the pod's default,
    DeepSeek V4.1 Flash, unless the pod's catalog overrides it for them.

## To do

- Ask the key's owner for a spending limit on the Mistral key (P5).
- Bench the Sowing and Diagnosis agents with DeepSeek V4.1 Flash once they
  are in the pod.
- Have a team member review the other 25 judged answers of the DeepSeek
  bench, first MKT-002 and MKT-005, in French.
- After PR #90 is merged: replace the Medium 3.5 profile by Large 4 in the
  pod's catalog, with `supports_vision: true` (from Mistral's model page) and
  `reasoning_effort: low`.
- Test whether the tokens of a called agent are counted, with the first
  version of the coordinator.

## Still to check

- Whether Ollama Cloud refuses requests once the prepaid balance is spent:
  not stated on Ollama's pages.
- The cost computed from tokens against the Ollama account's bill: not
  compared yet.
- The licence of the 1214 weights of DeepSeek V4.1 Flash: MIT for the 1017
  release, 1214 to be confirmed (`DEPENDANCES.md`).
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
- Ollama, pages read on 24 December 2026:
  - Cloud, "Data handling": <https://docs.ollama.com/cloud>
  - Cloud FAQ, zero data retention: <https://docs.ollama.com/cloud/faq>
  - Pricing and FAQ (privacy, hosting, partners, usage credits):
    <https://ollama.com/cloud>
  - Privacy Policy, last updated March 2026: <https://ollama.com/privacy>
- LiteLLM, BerriAI/litellm, MIT licence (`enterprise/` excluded).
- ADR-0001; PFE deliverable no. 1 v4.0 (EF-03, ENF-02, ENF-07).
- H-T4 trial: `docs/trials/ht4-photo-tool.md`.
