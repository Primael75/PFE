# H-T2: diagnosis time of the `diagnose_photo` tool on the server

Owners: Kelyan and Fatoumata (team 2). Sprint 1 review, item 5; sprint 2,
task F3.

H-T2 is read in the sense of the deliverable (sprint 1 review, item 5): the
farmer's photo is diagnosed on the server by the MCP tool `diagnose_photo`,
so the verdict comes from the tool time on the shared instance, p95 against
5 seconds. The measurement in a phone's browser (`ht2-latency.md`) is kept
as a complement: it shows that the model itself is light.

**Verdict (5 December 2026): passed.** On the shared instance, through a
Fred agent and Knowledge Flow, the tool time over 20 photos has a median of
0.49 s and a p95 of 3.6 s, under 5 seconds. The two slow calls (3.6 s and
4.3 s) are first calls after a pause; see "Open points".

**Done when:** a photo imported in Fred's team resources is diagnosed by
the tool, and the tool time is measured on the shared instance, from
Knowledge Flow, on 20 photos, with its p95 reported against 5 seconds.

## Method

- The tool `diagnose_photo` (`src/agritech/diagnosis/`) is called over
  streamable HTTP, as Fred calls it, by `scripts/measure_ht2.py`.
- **20 photos** of the validation split, never the locked test split, each
  diagnosed once. Two warm-up calls are not counted. The model is loaded
  when the server starts; the load time is read in the server log.
- Read on the 95th percentile of the tool time, against 5 seconds (ENF-01 for
  the diagnosis): a mean would hide the slow calls a farmer would wait for.
- Two measures, in this order:
  1. **on the server machine, photos in a folder**: the model time on the
     instance's hardware, without the network;
  2. **from Knowledge Flow**: the photos are attached in Fred and the tool
     downloads them, as in real use.

## Procedure (Kelyan and Fatoumata)

Prerequisites: `best.pt` in `src/agritech/diagnosis/weights/` (SHA-256 in
the brick's README), `uv sync` done, 20 photos of the validation split
copied into one folder, for example `ht2-photos/`.

**Measure 1, photo folder, on the server machine.** Terminal 1:

```bash
AGRITECH_PHOTO_DIR=ht2-photos \
  uv run uvicorn agritech.diagnosis.mcp_server:create_app --factory --port 8078
```

Note the line "Model loaded in ... s" of the log. Terminal 2:

```bash
uv run python scripts/measure_ht2.py --photo-dir ht2-photos --out ht2-folder.json
```

**Measure 2, from Knowledge Flow.**

1. Import the 20 photos in Fred's team resources (Resources > Team
   corpus), not in the chat: a photo attached in the chat cannot be read by
   the tool (403, see `ht4-photo-tool.md`). Copy their document uids into
   `ht2-uids.txt`, one per line.
2. Start the server pointing at Knowledge Flow:

   ```bash
   AGRITECH_KF_BASE_URL=http://<knowledge-flow-host>/knowledge-flow/v1 \
     uv run uvicorn agritech.diagnosis.mcp_server:create_app --factory --port 8078
   ```

3. Put a valid bearer in `AGRITECH_MEASURE_TOKEN` (never in a file under
   Git), then:

   ```bash
   uv run python scripts/measure_ht2.py --uids ht2-uids.txt --out ht2-kf.json
   ```

   If Knowledge Flow answers 401 or 403 without the delegation grant, add it
   to the query string of `--url` (`?person=...&run=...&agent=...`), as Fred
   does. The JSON file keeps the URL without its query string.

Copy the summaries of `ht2-folder.json` and `ht2-kf.json` into the table
below. The JSON files themselves stay out of Git.

## First results (21 November 2026, before the template)

Measured on a laptop with an earlier wrapper of the same model (stdio, photo
sent in the call), not yet with this tool. Intel Core i5-8365U, 16 GB, no GPU,
CPU inference. 50 CCMT photos drawn at random across the four crops (seed 42).

| Photos | Size | Calls | Median | p95 |
| --- | --- | --- | --- | --- |
| CCMT as provided | 26 to 82 KB | 50 / 50 | 0.048 s | 0.050 s |
| Enlarged to phone size (4032 x 3024) | 0.8 to 1.7 MB | 50 / 50 | 0.411 s | 0.467 s |

## Results with this tool

### Measure 1, photo folder, on Kelyan's laptop (24 November 2026)

Not yet the instance: same procedure, run on a laptop (Intel Core i5-8365U,
16 GB, no GPU, Windows, CPU inference). 20 photos sent by Fatoumata, one per
class or close (36 to 89 KB), each diagnosed once after two warm-up calls.

| Measure | Value |
| --- | --- |
| Model load time at startup | 9.8 s and 10.3 s (57 s on the very first start, right after installing PyTorch) |
| Calls | 20 / 20 answered, no error |
| Tool time seen by the client: min / median / p95 / max | 0.041 s / 0.054 s / **0.115 s** / 0.201 s |
| Model time in the server log, without HTTP | 36 to 194 ms (494 ms on the first warm-up call) |
| p95 under 5 s | **yes** |
| Answers | 19 of 20 match the class in the file name; `08_tomato_verticulium_wilt` answered `tomato_septoria_leaf_spot` (0.59). No `uncertain`: no `calibration.json` yet |

The load time is paid once, when the server starts, never on a farmer's
photo.

### Measure 1, photo folder, on Fatoumata's laptop, with calibration (3 December 2026)

Not yet the instance: same procedure, on Fatoumata's laptop (WSL, CPU
inference), with `calibration.json` of F1 next to `best.pt` (temperature
0.6963, threshold 0.6547). 20 photos of the validation split drawn at random
(seed 42), 30 to 65 KB, each diagnosed once after two warm-up calls.

| Measure | Value |
| --- | --- |
| Model load time at startup | 4.2 s |
| Calls | 20 / 20 answered, no error |
| Tool time seen by the client: min / median / p95 / max | 0.023 s / 0.026 s / **0.028 s** / 0.028 s |
| p95 under 5 s | **yes** |
| Answers | 17 diagnoses, 16 of them match the class in the file name; 3 `uncertain` |

A first run the same day, without `calibration.json`, gave 0.022 s /
0.025 s / 0.043 s / 0.068 s and no `uncertain`: the calibration changes the
answers, not the time.

### Measure on the instance, from Fred (5 December 2026)

Measured by Fatoumata, on the shared instance (Messan's machine, Fred
v3.13.0, local k3d cluster). Diagnosis server started by Messan from branch
`feat/diagnose-photo-real-input`, with `best.pt` of run1 and its
`calibration.json`, reading photos from Knowledge Flow.

Method: the 20 photos of the local measure (validation split, seed 42) were
imported into the team resources (folder `ht2-measure`); their document
uids were read in the browser (response of `documents/metadata/browse`).
The test agent Hortest was asked to diagnose each photo, one message per
photo. The time is the latency of the step "Diagnose Photo" shown by Fred:
it covers the MCP call, the download from Knowledge Flow and the diagnosis,
measured on the instance. No warm-up call is removed.

| Measure | Value | How |
| --- | --- | --- |
| Machine of the instance (CPU, memory, GPU) | not noted (Messan's laptop, WSL) | |
| Model load time at startup | not noted | server log |
| Measure 1, photo folder | not done: the folder measure was run on Fatoumata's laptop only (above) | |
| Measure 2, from Knowledge Flow: calls, median / p95 / max | 20 calls, all answered: 0.491 s / **3.6 s** / 4.3 s | latency of "Diagnose Photo" in Fred |
| Same, without the two first calls after a pause (18 calls) | median 0.489 s, max 1.2 s | |
| p95 under 5 s, measure 2 | **yes** | |
| A photo of the team resources diagnosed through a Fred agent | **yes**: first done by Messan on 3 December (`h-t4-option-a.md`), then the 20 photos above | |
| Source cited in the answers | `Agritech diagnosis model (best.pt da24a99f, 22 classes, calibrated 2026-12-01)`, checked in the tool result | tool step in Fred |
| Answers | 17 diagnoses, 16 match the class in the file name; 3 `uncertain` (the three `tomato_leaf_blight`). Same answers as the local measure on the same photos | file names |

The p95 is read by nearest rank: with 20 calls, the 19th time once sorted.

| # | Photo | Answer of the tool | Confidence | Tool time |
| ---: | --- | --- | ---: | ---: |
| 1 | `cashew_anthracnose_anthracnose1628_.jpg` | cashew_healthy | 0.86 | 3.600 s |
| 2 | `cashew_anthracnose_anthracnose200_.jpg` | cashew_anthracnose | 0.69 | 0.721 s |
| 3 | `cashew_anthracnose_anthracnose272_.jpg` | cashew_anthracnose | 0.99 | 0.493 s |
| 4 | `cashew_healthy_healthy1197_.jpg` | cashew_healthy | 0.88 | 0.366 s |
| 5 | `cashew_healthy_healthy131_.jpg` | cashew_healthy | 0.98 | 0.517 s |
| 6 | `cashew_healthy_healthy296_.jpg` | cashew_healthy | 0.99 | 0.489 s |
| 7 | `cashew_healthy_healthy543_.jpg` | cashew_healthy | 1.00 | 0.391 s |
| 8 | `cashew_leaf_miner_leaf miner1314_.jpg` | cashew_leaf_miner | 0.99 | 0.356 s |
| 9 | `cashew_red_rust_red rust560_.jpg` | cashew_red_rust | 0.76 | 4.300 s |
| 10 | `cassava_bacterial_blight_bacterial blight1119_.jpg` | cassava_bacterial_blight | 0.83 | 0.367 s |
| 11 | `cassava_bacterial_blight_bacterial blight1834_.jpg` | cassava_bacterial_blight | 0.87 | 1.200 s |
| 12 | `cassava_green_mite_green mite900_.jpg` | cassava_green_mite | 0.98 | 0.541 s |
| 13 | `maize_grasshoper_grasshoper82_.jpg` | maize_grasshoper | 0.99 | 0.422 s |
| 14 | `maize_leaf_blight_leaf blight168_.jpg` | maize_leaf_blight | 1.00 | 0.475 s |
| 15 | `maize_leaf_spot_leaf spot309_.jpg` | maize_leaf_spot | 0.72 | 0.647 s |
| 16 | `maize_streak_virus_streak virus455_.jpg` | maize_streak_virus | 0.88 | 0.408 s |
| 17 | `tomato_leaf_blight_leaf blight360_.jpg` | uncertain | 0.51 | 0.489 s |
| 18 | `tomato_leaf_blight_leaf blight497_.jpg` | uncertain | 0.59 | 0.800 s |
| 19 | `tomato_leaf_blight_leaf blight513_.jpg` | uncertain | 0.39 | 0.337 s |
| 20 | `tomato_verticulium_wilt_verticulium wilt91_.jpg` | tomato_verticulium_wilt | 0.96 | 0.738 s |

Calls 1 and 9 are the two slow ones. Call 1 was the first of the series;
call 9 was the first after Fred itself had restarted (the instance answered
503, then "Bad Gateway", for a few minutes). A control call before the
series, right after the server was started on this branch, took 2.7 s.

Answers were read in the agent's message, which translated the class names
into French; each one was mapped back to its class.

## Open points

- **First call after a pause: 2.7 to 4.3 s**, against 0.3 to 1.2 s for the
  following calls (and 7 s in the option A trial). The model is loaded when
  the server starts, so the extra time is elsewhere: the first download from
  Knowledge Flow, the opening of the MCP session or the first run of the
  network. Still under 5 s here, but close: to measure apart in sprint 3, and
  a warm-up call at start-up to consider.
- `calibration.json` must be next to `best.pt` on the instance too:
  otherwise the model never answers `uncertain`, and the source cited in
  every answer ends with `not calibrated`.
- No off-topic class is trained yet (EF-16): with the threshold alone, 19
  false diagnoses on 100 off-topic photos (`diagnosis-off-topic.md`).
- In the H-T4 trial, the agent answered from the document search instead of
  calling the tool when the photo was a team document: the test agent must
  be told to call `diagnose_photo`.
- Knowledge Flow accepted the forwarded bearer and grant for team documents
  (`raw_content` 200, option A trial); photos attached in the chat stay
  unreadable (403).
- The agent translated the class names in its answer, although its
  instructions ask it to return the tool's result unchanged: the Diagnosis
  agent of sprint 3 must keep the class name and the source as given.