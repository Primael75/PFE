# H-T2: diagnosis time of the `diagnose_photo` tool on the server

Owners: Kelyan and Fatoumata (team 2). Sprint 1 review, item 5; sprint 2,
task F3.

H-T2 is read in the sense of the deliverable (sprint 1 review, item 5): the
farmer's photo is diagnosed on the server by the MCP tool `diagnose_photo`,
so the verdict comes from the tool time on the shared instance, p95 against
5 seconds. The measurement in a phone's browser (`ht2-latency.md`) is kept
as a complement: it shows that the model itself is light.

**Verdict: pending** the measurement on the instance. Every measurement so
far, on laptops, gives a p95 far under 5 seconds.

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

### Measure on the instance (to fill in)

Date: ____ . Measured by: ____ .

| Measure | Value | How |
| --- | --- | --- |
| Machine of the instance (CPU, memory, GPU) | | by hand, or `lscpu` and `free -h` |
| Model load time at startup | | server log |
| Measure 1, photo folder: calls, median / p95 / max | | `ht2-folder.json` |
| Measure 2, from Knowledge Flow: calls, median / p95 / max | | `ht2-kf.json` |
| p95 under 5 s, measure 2 | | yes / no |
| A photo of the team resources diagnosed through a Fred agent | | yes / no, with the answer |
| Source cited in the answers | | must end with `calibrated 2026-12-01` |

## Open points

- `calibration.json` must be next to `best.pt` on the instance too:
  otherwise the model never answers `uncertain`, and the source cited in
  every answer ends with `not calibrated`.
- No off-topic class is trained yet (EF-16): with the threshold alone, 19
  false diagnoses on 100 off-topic photos (`diagnosis-off-topic.md`).
- In the H-T4 trial, the agent answered from the document search instead of
  calling the tool when the photo was a team document: the test agent must
  be told to call `diagnose_photo`.
- Knowledge Flow may refuse the forwarded bearer (open question of H-T4).
  If so, measure 2 waits for the template's service identity (task M5) and
  measure 1 is reported alone, with that limit written here.