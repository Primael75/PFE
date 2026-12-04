# H-T4, option A: a photo imported into Fred reaches the diagnosis tool

Owner: Messan. Sprint 2 plan, task M1.

**Done when:** `diagnose_photo` receives a real photo uploaded into Fred.
The note gives the method, the result, the measured time, and a fallback
if the trial fails.

**Verdict (2026-12-03): passed.** A photo imported into the Agritech team's
resources is read by `diagnose_photo` through Knowledge Flow, on behalf of
the caller, and diagnosed. See the limits below for what remains for F3.

## Context

The sprint 1 trial (`docs/trials/ht4-photo-tool.md`) showed that a photo
attached in the chat cannot be read by a tool: Knowledge Flow does not keep
the original file and answers 403 on `raw_content`. Option A keeps the photo
out of the chat: the user imports it into the team's resources, where it is
stored as is and gets the team's permissions.

## Method

Setup: local k3d cluster `fred`, Fred v3.13.0. The diagnosis server runs in
WSL, from branch `test/h-t4-option-a` (based on `pre-integration`, with the
calibration of F1):

```bash
uv sync --group diagnosis --group rainfall
AGRITECH_KF_BASE_URL=http://localhost:8088/knowledge-flow/v1 \
  uv run uvicorn agritech.diagnosis.mcp_server:create_app --factory \
  --host 0.0.0.0 --port 8078
```

- Weights: `best.pt` of run1 and its `calibration.json`, from the team's
  Drive, in `src/agritech/diagnosis/weights/`. SHA-256 of `best.pt` checked:
  `da24a99f6d601c9783289f0ebb83ed6ae2515a284e7f223a49247b67d178b551`.
- Catalog: entry `mcp-agritech-diagnosis` in `deploy/k3d/fred-values.yaml`
  (`http://host.docker.internal:8078/mcp`, `auth_mode: delegated`). Fred
  was redeployed so that the entry is loaded.
- Test agent in the Agritech team, with only the tool "Agritech photo
  diagnosis" (an unreachable server would block the whole agent). Its
  instructions: call `diagnose_photo` with the given uid and return the
  tool's result unchanged, or the exact error.
- Photo: a cassava leaf (yellowing, brown patches), imported into the
  team's resources. Its `document_uid` was read in the browser's developer
  tools (Network tab, response of `documents/metadata/browse`).
- Prompt: "Diagnostic moi la photo dont l'uiid est
  :"4c71b194a5924932b11d78bd661c63ca"", sent twice.

An earlier run with the example tool `inspect_photo` (port 8077) had
already received a 200 from `raw_content` on a team document.

## Result

Server log of the first call (grant values replaced by `<...>`):

```text
17:19:11,803 GET http://localhost:8088/knowledge-flow/v1/raw_content/4c71b194a5924932b11d78bd661c63ca?person=<...>&run=<...>&agent=<...> "HTTP/1.1 200 OK"
17:19:16,019 diagnose_photo 4c71b194a5924932b11d78bd661c63ca: cassava_brown_spot (0.98) in 7012 ms
POST /mcp?person=<...>&run=<...>&agent=<...> 200 OK
```

Answer of the agent, both times, returned as given by the tool:

> cassava_brown_spot label, source: Agritech diagnosis model (best.pt, 22
> classes), as of 2026-12-03, confidence 98%

| Measure | First call | Second call |
| --- | --- | --- |
| `raw_content` | 200 | not noted |
| Tool time, server side (`in ... ms`) | 7,012 ms | not noted |
| Tool step as shown in Fred ("Diagnose Photo") | 8.9 s | 1.3 s |
| Result | `cassava_brown_spot`, 0.98 | same |

Reading of the figures:

- The agent called `diagnose_photo` with the uid; it did not use document
  search instead, as it did in sprint 1. The instructions of the test agent
  and the uid given in the prompt are enough.
- The first call is above the 5 s of ENF-01. The second is at 1.3 s. The
  difference matches the loading of the model, which the server does on the
  first call only (`_get_classifier`). The load time itself was not noted.
- About 1.9 s separate Fred's time (8.9 s) from the server's (7.0 s) on the
  first call: the MCP exchange (session opening, three POST requests).
- One photo, two calls: no median or p95. The real class of the photo was
  not checked against a reference label.

## Limits, for F3

1. **Finding the uid.** Here it was read in the developer tools. A farmer
   cannot do that: the agent must find the uid of the imported photo itself
   (sprint 3, Diagnosis agent).
2. **First call above 5 s.** Loading the model when the server starts,
   instead of on the first call, would remove it from the user's wait. To
   decide in F3.
3. **Latency on the instance.** H-T2 must be measured on the instance with
   several photos (p95), as F3 plans; this trial gives two calls only.
4. **Use is less natural** than attaching the photo in the chat (option A's
   known limit, sprint 1 note).

## Fallback

Not needed: the trial passed. If option A turns out to be too awkward for
users, option B (an Agritech application in Fred that receives the photo
and calls the service) stays the target described in the sprint 1 note, to
be decided in an ADR.
