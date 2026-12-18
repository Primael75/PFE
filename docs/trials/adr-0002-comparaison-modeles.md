# ADR-0002: default model of the agents, public sources and validation protocol

Owner: Messan. Sprint 3 plan, task M4.

**Question:** which Mistral model should the agents use by default?

**Status (2026-12-18):**

- Provisional choice, from public sources: **Mistral Small 4**, on cost.
- Validation on our own questions: **not run**. The protocol is below; the
  results table is empty on purpose.

## Hypothesis

Mistral Small 4 is good enough for our agents: it calls the expected tool
and reports the tool's figures correctly, at the lowest cost of the models
compared. Public benchmarks do not settle this (see "Conclusion of the public
sources"); the validation does.

## Provisional choice from public sources

All pages were read on 2026-12-18. Prices are in US dollars per million
tokens.

### Candidates

| | Mistral Small 4 | Mistral Large 4 | Mistral Medium 3.5 |
| --- | --- | --- | --- |
| Role here | provisional default | compared in the validation | deprecated candidate |
| Input price | 0.15 [1] | 0.70 [1] | 1.50 [2] |
| Output price | 0.60 [1] | 2.10 [1] | 7.50 [2] |
| Accepts images | yes [3] | yes [4] | yes [5] |
| Function calling | yes [3] | yes [4] | yes [5] |
| Reasoning can be turned off | yes [6] | no [7] | yes [8] |
| Status at Mistral | available | available | deprecated 2026-10-31, retired 2027-04-30 [9] |

- **Medium 3.5 is ruled out by its status, not by its scores.** Mistral
  recommends Large 4 in its place [5]. After the retirement date, a request
  either fails or is answered by the replacement at the replacement's price
  [10]. Its figures are kept here for the record.
- **Its price is not on the official price list any more.** The figure above
  is the one of Mistral's launch post [2]; Artificial Analysis still lists
  the same one [11].
- **Large 4 costs less than Medium 3.5.** This settles the doubt noted in the
  first version of the ADR.
- **Cost against Small 4:** Large 4 is about 4.7 times the input price and
  3.5 times the output price; Medium 3.5 is 10 and 12.5 times.

### Benchmarks

Higher is better. Compare figures within a row only: the rows are different
benchmarks or different evaluators.

| Measures | Benchmark | Small 4, reasoning off | Small 4, reasoning on | Medium 3.5, reasoning on | Evaluator |
| --- | --- | --- | --- | --- | --- |
| Tool use | tau2-Bench Telecom | 18.4% | 41.2% | 94.2% | Artificial Analysis [11] |
| Tool use | tau3 Telecom | not found | 47.1 (a) | 91.4 | Mistral [8] |
| Tool use | tau3 Airline | not found | 38.5 (a) | 72.0 | Mistral [8] |
| Tool use | tau3 Retail | not found | 67.8 (a) | 76.1 | Mistral [8] |
| Instruction following | IFBench | 32.8% | 48.2% | 68.8% | Artificial Analysis [11] |
| Instruction following | IFBench | 35.7 | 48 | 69.0 | Mistral [6], [8] |

(a) Mistral's chart does not state the reasoning setting of Small 4. The
companion chart on the same page says that all its models ran with maximum
reasoning; we assume the same here.

Not found:

- **Large 4:** no score on these benchmarks, so it cannot be placed in this
  table.
- **French:** no benchmark figure usable for both Small 4 and Medium 3.5.
  Mistral lists French among the languages of both models [6], [8], which is
  a statement and not a measurement.

### Conclusion of the public sources

**Provisional default: Mistral Small 4, on cost.** It is the cheapest of the
three, accepts the photos of the Diagnosis agent, and limits what we spend on
a lent key that has no cap (ADR-0002, decision 3).

**This choice is not based on quality: Small 4 is much weaker on tool use.**
On tau2-Bench Telecom it scores 41.2% with reasoning, against 94.2% for
Medium 3.5. With reasoning off it falls to 18.4%. This is the trade-off of
our own mitigation: turning reasoning off for the team lowers the cost, and
takes away more than half of Small 4's score on that benchmark.

**What these figures do not say.** Public benchmarks measure the models in
general: not on our questions, not with our tools, and not in French. The
tau benchmarks simulate long customer-service conversations, while each of
our comparison questions expects one or two tools. Small 4 may do better on
our questions than these scores suggest, or not: this is why the validation
below remains necessary.

## Validation on our questions

**Status: not run.** The questions cover the three axes, and the Agritech pod
has only a markets test agent (PR #90, under review).

**Condition to run it:** the Sowing, Diagnosis and Markets agents are in the
pod, with their tools, and points 1 to 3 of "To check before the run" are
settled.

### Protocol

**Questions.** The 10 questions marked `"set": "comparison"` in
`tests/agents/reference/questions.jsonl`:

| Axis | Questions |
| --- | --- |
| Diagnosis | DIAG-002, DIAG-003, DIAG-006, DIAG-010 |
| Sowing | SOW-001, SOW-002, SOW-003 |
| Markets | MKT-001, MKT-002, MKT-003 |

They are in English. The validation therefore says nothing about French,
unless a French version is added.

**Configurations.** Same provider, same key, same pod:

| Configuration | Model | Reasoning | Why |
| --- | --- | --- | --- |
| A | Small 4 | off | the cheapest setting, and the default of the Agritech team today |
| B | Small 4 | on (`high`) | measures what turning reasoning off costs us |
| C | Large 4 | on (`low`) | the alternative, at its lowest reasoning level |

**Runs.** 3 per question and configuration: 10 x 3 x 3 = 90 runs, each in a
new session so that no run sees the history of another.

**Call.** `POST /agritech/agents/v2/agents/evaluate` on our pod. Each axis
agent is called directly, not through the coordinator: Fred does not pass the
user's model choice on to an agent called by another.

**How the model is switched (Fred v3.21.0).** In the request's
`runtime_context`, with the agent given by `agent_instance_id` and the team
by `team_id`:

- `chat_profile_id`: the profile of the model, for instance
  `chat.mistral.small`. It is the conversation's model choice and outranks the
  agent's recommended model. Fred ignores it, with a log line, when the team
  may not use the model: check `model_name` in each answer.
- `reasoning`: `true` for B and C, absent or `false` for A. It only works if a
  platform admin has turned reasoning on for that model; otherwise Fred
  answers without it.

**Trap with Large 4.** Large 4 always reasons: it refuses
`reasoning_effort: none`, and uses `high` when the setting is omitted [7].
When reasoning is off, Fred removes the setting from the call
(`model_routing/provider.py`). "Reasoning off" in Fred therefore runs
Large 4 at its highest level, not its lowest. Configuration C needs
`reasoning_effort: low` in the profile **and** reasoning on in Fred.

**Recorded for each run.** From Fred's answer (`EvalTrace`): `output`,
`model_name`, `tools_called`, `steps`, `latency_ms`, `token_usage` (input and
output), `error`. Added by us: correct or not, and the estimated cost.

**Scoring.** With the rules of `docs/evaluation/README.md`. An answer is
correct when all its `required_points` are present, no `forbidden` item
appears, every figure comes from a tool or a cited source, and the refusal
or referral matches what is expected. The tool call is correct when all the
`expected_tools` are called.

**Estimated cost.** Input tokens x input price + output tokens x output
price, with the official prices read again on the day of the run. Fred's own
estimated cost cannot be used: its rates ship at 0, so it is always 0.

### To check before the run

1. **Access to Large 4.** Not verified yet that the lent key can call it.
2. **Large 4 in the pod.** Its profile is not in the pod's catalog. It is to
   be added after PR #90 is merged, with `supports_vision: true` (Mistral's
   model page lists image input [4]; Fred's own catalog does not declare it).
3. **The photos** of DIAG-002 and DIAG-003: imported into the team's
   resources, so that `diagnose_photo` can read them
   (`docs/trials/h-t4-option-a.md`).
4. **The script.** The evaluation bench (PR #89, draft) sends the questions
   to `/agents/evaluate` but does not set `chat_profile_id` or `reasoning`
   yet.
5. **Spending.** The key has no cap. Estimate the cost of the 90 runs from a
   first question before starting the series.

### Results

None: the validation has not been run.

| Question | Model | Reasoning | Run | Correct answer | Expected tool called | Time (ms) | Input tokens | Output tokens | Estimated cost (USD) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Conclusion

- **Today:** Small 4 is the default, provisionally and on cost.
- **After the validation:** the result confirms Small 4 (with or without
  reasoning) or replaces it by Large 4. The team decides, from the share of
  correct answers, the share of correct tool calls, and the cost per
  question.

## Sources

Read on 2026-12-18.

1. Mistral, API pricing: <https://docs.mistral.ai/inference/pricing>
2. Mistral, launch post of Medium 3.5:
   <https://mistral.ai/news/vibe-remote-agents-mistral-medium-3-5>
3. Mistral, model page of Small 4:
   <https://docs.mistral.ai/models/mistral-small-4-0-26-03>
4. Mistral, model page of Large 4:
   <https://docs.mistral.ai/models/mistral-large-4-0>
5. Mistral, model page of Medium 3.5:
   <https://docs.mistral.ai/models/mistral-medium-3-5-26-04>
6. Mistral, model card of Small 4 (IFBench read on its chart):
   <https://huggingface.co/mistralai/Mistral-Small-4-119B-2603>
7. Mistral, release note of 2026-10-29 on the reasoning effort of Large 4:
   <https://docs.mistral.ai/resources/release-notes/2026-10-29-mistral-large-4-reasoning-effort-update>
8. Mistral, model card of Medium 3.5 (tau3 and IFBench read on its charts):
   <https://huggingface.co/mistralai/Mistral-Medium-3.5-128B>
9. Mistral, deprecated and retired models: <https://docs.mistral.ai/models>
10. Mistral, model lifecycle policy:
    <https://docs.mistral.ai/inference/model-lifecycle>
11. Artificial Analysis, Medium 3.5 against Small 4:
    <https://artificialanalysis.ai/models/comparisons/mistral-medium-3-5-vs-mistral-small-4>

Fred is read at v3.21.0, commit `e97627a`: `fred_sdk/contracts/context.py`,
`fred_sdk/contracts/eval.py`, `fred_runtime/model_routing/provider.py`,
`fred_core/kpi/model_impact_factors.yaml`.
