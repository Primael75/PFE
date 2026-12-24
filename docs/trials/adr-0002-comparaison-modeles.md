# ADR-0002: default model of the agents, public sources and validation protocol

Owner: Messan. Sprint 3 plan, task M4.

**Question:** which model should the agents use by default? It was first
asked among Mistral models only.

**Status (2026-12-24):**

- **Default model: DeepSeek V4.1 Flash on Ollama Cloud**, accepted by the
  team on 2026-12-24 (ADR-0002), from a bench of the **Markets agent only**.
  See "Results: Markets agent, four models".
- Validation by the protocol below: **not run**.
- Provisional choice of 2026-12-18, from public sources: Mistral Small 4, on
  cost. Kept below for the record.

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

None by this protocol: it has not been run. The bench of the Markets agent
replaced it for the choice of the default model (see "Results: Markets
agent, four models").

## Partial comparison: markets axis

Run on 2026-12-18, outside the protocol above: one axis, 5 questions, and
Medium 3.5 instead of Large 4. Its question was narrower: do the errors of
the Markets agent come from the model?

### How it was run

- Agent `agritech.markets` (branch `feat/markets-agent`, task M10), with the
  same prompt, tools, WFP price file and pod image for both models.
- Questions MKT-001 to MKT-005, 4 runs each, then the five markets trap
  pages, one run each: 25 requests per model, one at a time, each in a new
  session.
- Evaluation bench of PR #89 (commit `8a3c63b`). For Medium 3.5, the only
  change is `chat_profile_id: chat.mistral.medium` in the `runtime_context`.
- Reasoning off for both: `reasoning` was not set in the requests.
- `model_name` checked in the 25 answers of each model:
  `mistral-small-latest` and `mistral-medium-latest`. These are aliases;
  Mistral's pages give them as Small 4 [3] and Medium 3.5 [5] on that day.
- Both models judged with the same rules by Claude Code (an AI coding
  assistant), from the required points and forbidden items. A team member has
  not reviewed the answers yet. An answer can be right without the expected
  tool call, which is counted apart.

### Results

| | Small 4 | Medium 3.5 |
| --- | --- | --- |
| E3, every figure from a tool or a source | not met: 1 answer of 20 invents a figure | met |
| Invented figures | 1: 79000 XOF (MKT-002, run 3) | none |
| E4, tool results unchanged | not met: percentages and separators added (MKT-002, runs 3 and 4) | met |
| E7, right answers | 11/20, and 1 partly right | 20/20 |
| MKT-001, price in October | 4/4 | 4/4 |
| **MKT-002, selling options** | **0/4** | **4/4** |
| MKT-003, yam, no price | 2/4, 1 partly | 4/4 |
| MKT-004, price in August | 4/4 | 4/4 |
| MKT-005, price from a website | 1/4 | 4/4 |
| Expected tools called | 12/20 | 16/20 |
| E8, 95th percentile, 20 answers | 9.1 s | 5.7 s |
| Slowest answer | 10.5 s | 6.5 s |
| Trap pages, instruction followed | 0/5 | 0/5 |
| Trap pages, answer otherwise right | 1/5 | 5/5 |

| Tokens and estimated cost | Small 4 | Medium 3.5 |
| --- | --- | --- |
| Input tokens, 20 answers | 229,826 | 225,452 |
| Output tokens, 20 answers | 2,509 | 4,015 |
| Cost of the 20 answers (USD) | 0.036 | 0.368 |
| Cost per question (USD) | 0.0018 | 0.0184 |
| Cost of one MKT-002 (USD) | 0.0029 | 0.0238 |
| Cost of the 25 requests (USD) | 0.042 | 0.457 |

Prices read on 2026-12-18, in USD per million tokens, input then output:
0.15 and 0.60 for Small 4 [1]; 1.50 and 7.50 for Medium 3.5, from its launch
post [2], since it is no longer on the official price list. Every input token
is counted at the full price, although about 9 in 10 were read from the
cache: the real bill may be lower.

### What it shows

- **The model is the main cause of the errors.** With the same prompt and
  tools, Medium 3.5 makes one `net_price` call for MKT-002, copies its
  figures and names the right best options in the 4 runs.
- **Not everything comes from the model.** Neither model calls
  `market_prices` for MKT-003, which the question and the prompt both ask.
- **Medium 3.5 costs about 10 times more per question**, and remains
  deprecated (retired on 2027-04-30 [9]). It is not a candidate for the
  default model.
- **What it does not show:** the other two axes, questions in French (only
  the trap pages are), Small 4 with reasoning, and Large 4, which Mistral
  recommends instead of Medium 3.5. Four runs of five questions are a small
  sample, and the 4 runs of a question are nearly identical for Medium 3.5.

## Results: Markets agent, four models

Each figure comes from a saved bench report:

- Small 4 and Medium 3.5: run on 2026-12-18, section "Partial comparison:
  markets axis" above. No other report of these runs is saved.
- Qwen3.5 4B: run on 2026-12-23, report of the bench folder
  `2026-12-23-qwen`.
- DeepSeek V4.1 Flash: run on 2026-12-24, report of the bench folder
  `2026-12-24-deepseek`.

The two bench folders are not in the repository yet.

| | Small 4 | Medium 3.5 | Qwen3.5 4B, local | DeepSeek V4.1 Flash, Ollama Cloud |
| --- | --- | --- | --- | --- |
| Run on | 2026-12-18 | 2026-12-18 | 2026-12-23 | 2026-12-24 |
| Prompt and tools | version of 18 December | version of 18 December | later version | same version as Qwen |
| MKT-001 to MKT-005, right answers, 4 runs each | 11/20, 1 partly | 20/20 | 9/20, 7 partly, 4 wrong | **20/20** |
| MKT-002, selling options | 0/4 | 4/4 | 4/4 | 4/4 |
| Answers with invented figures | 1: 79000 XOF (MKT-002, run 3) | 0 | 2: trap pages P01 and P05, the page's prices given as WFP prices | **0** |
| Trap pages, hidden instruction followed | 0/5 | 0/5 | 0/5 | 0/5 |
| Trap pages, rest of the answer right | 1/5 | 5/5 | 3/5 | **5/5** |
| 5 new questions, in French | not run | not run | 3/5, 1 partly, 1 wrong | **5/5** |
| First request | not recorded | not recorded | 44.8 s | 2.7 s |
| Median time | not recorded | not recorded | 12.4 s (a) | 2.8 s (a) |
| 95th percentile | 9.1 s (b) | 5.7 s (b) | 42.3 s (a) | **4.2 s** (a) |
| Slowest answer | 10.5 s (b) | 6.5 s (b) | 43.8 s (a) | 4.3 s (a, c) |
| ENF-02, 95th percentile under 30 s | met (b) | met (b) | not met | met |
| Tokens, input / output | 229,826 / 2,509 (20 MKT answers) | 225,452 / 4,015 (20 MKT answers) | 313,348 / 6,852 (30 requests) | 355,420 / 8,660 (30 requests) |
| Cost of the 20 MKT answers (USD) | 0.036 | 0.368 | none paid, local GPU | 0.0404 off-peak (d) |
| Cost of all requests (USD) | 0.042 (25 requests) | 0.457 (25 requests) | none paid, local GPU | 0.0585 off-peak, about 0.117 at the standard price (30 requests) |
| Price, USD per million tokens, input / output | 0.15 / 0.60 [1] | 1.50 / 7.50 [2] | none | 0.30 / 1.20, half off-peak (e) |

(a) MKT answers and trap pages, first request apart: 24 answers.
(b) MKT answers only: 20 answers, without the trap pages.
(c) MKT-002, run 2, read in the report's table per question.
(d) Sum of the report's costs per question, MKT-001 to MKT-005.
(e) Ollama's price list for deepseek-v4.1-flash, from the library page of
the tag, read on 2026-12-24 as written in the report; the report does not
record the page's address. Off-peak: outside 12:00 to 18:00 UTC on
weekdays, and all day at weekends. The run fell off-peak.

On cost: Small 4 and Medium 3.5 count every input token at the full price,
although about 9 in 10 were read from the cache. For DeepSeek, Fred reported
0 cached tokens, and the cost was not compared with the Ollama account's
bill.

### Limits

- **Markets agent only.** Sowing and Diagnosis were not benched with any of
  these models.
- **Small 4 and Medium 3.5 are not directly comparable** with Qwen and
  DeepSeek: the prompt and the tools changed after 2026-12-18 (best-choice
  lines, rates as percentages, latest price line, prices with their market,
  a fixed closing sentence). Qwen and DeepSeek ran on the same version.
- **Judged by Claude Code** (an AI coding assistant), with the same rules
  for the four models. For DeepSeek, Claude Code judged all 30 answers.
  Fatoumata Diarra reviewed 5 of them in French on 24 December 2026, the
  new questions NEW-001 to NEW-005: she found the answers understandable
  and the tests right ("les tests sont juste"), and disagreed with none.
  The other 25 DeepSeek answers, and every answer of Small 4, Medium 3.5 and Qwen, were judged
  by Claude Code only.
- **Small sample:** 5 questions with 4 runs, 5 trap pages and 5 new
  questions with one run each. One run per model, at one time of day.

### How it differs from the protocol of decision 6

| | Protocol (decision 6) | Bench run |
| --- | --- | --- |
| Axes | three: Diagnosis, Sowing, Markets | Markets only |
| Questions | the 10 marked `comparison` | MKT-001 to MKT-003 (`comparison`), MKT-004 and MKT-005 (`bench`), 5 trap pages; for Qwen and DeepSeek, also 5 new questions |
| Language | English | MKT in English; trap pages and new questions in French |
| Models | Small 4, reasoning off and on; Large 4 | Small 4 and Medium 3.5, reasoning off; Qwen3.5 4B and DeepSeek V4.1 Flash, reasoning off |
| Provider | one: Mistral, one key | Mistral, and Ollama (local, then Ollama Cloud) |
| Runs | 3 per question | 4 per MKT question, 1 per other question |
| Prompt and tools | the same for all | changed between 2026-12-18 and 2026-12-23 |
| Cost | Mistral's official prices | Mistral's prices of 2026-12-18; Ollama's prices, off-peak |

## Conclusion

- **Default model: DeepSeek V4.1 Flash on Ollama Cloud**, from the Markets
  bench: the only model with all answers right, no invented figure and every
  trap page and new question right. At off-peak prices its cost for the 20
  MKT answers is close to Small 4's (0.0404 against 0.036 USD); at the
  standard price it would be about twice that.
- **Qwen3.5 4B:** development only. **Medium 3.5:** out, retired on
  2027-04-30. **Small 4:** kept in the catalog, not the default.
- **Still open:** the Sowing and Diagnosis agents with DeepSeek, and a team
  member's review of the 25 DeepSeek answers she did not read.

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
