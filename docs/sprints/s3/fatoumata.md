# Sprint 3 delivery: Fatoumata

| | |
| --- | --- |
| Team | 2, Diagnosis |
| Role | Person A: photo diagnosis model and its data |
| Date | 25 December 2026 |
| Scope | Ghana (CCMT, 4 crops, 22 classes, then 23 with `hors_sujet`); Tanzania prepared for H-B |
| Validation | Kadidiatou |
| Pull requests | F5: #103 `feat/off-topic-class`; F6: #102 `docs/maize-tanzania-prepared`; F7: #101 `test/diagnosis-first-call`; F8: review of #96 (K6, Kelyan) |
| Jira | F5: PFE-56; F7: PFE-57; F6: PFE-58; F8: PFE-59 |

## Summary

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| F5: class `hors_sujet` (EF-16, CA-05) | Done, ready for review | **3 false diagnoses on 100** off-topic photos (19 before, limit 5); J1 rule kept (90.8 % right among the diagnoses given); crop splits and locked test split unchanged | `docs/data/off-topic-training.md`, `docs/trials/diagnosis-off-topic.md`, `docs/trials/diagnosis-calibration.md`, #103 |
| F6: Tanzanian set prepared for H-B | Done, ready for review | 9,356 photos, counts per class and split, SHA-256 of the archives and of the locked evaluation split; no measurement | `docs/data/maize-tanzania.md`, #102 |
| F7: first call after a pause (ENF-01) | Done with a declared limit | Two measured causes: first run of the model, first download from Knowledge Flow; warm-up tried, no measurable gain on a laptop | `docs/trials/ht2-diagnosis-time.md`, #101 |
| F8: review of the Diagnosis agent (K6) | Done | Class names kept unchanged: yes; source with the model version: to be made precise | review on #96 |

## 1. F5: class `hors_sujet`

**Training photos** (`docs/data/off-topic-training.md`): 997 photos, all
under CC BY 4.0, distinct from the 100 measure photos of sprint 2: soil 250
(SoilClass `train_data`), other plants 247 (groundnut leaves, A Database of
Leaf Images), objects 250 (CORe50), hands 250 (HandGesture-5G and 10 team
photos taken in the field). Exact copies of measure photos removed (MD5);
each photo compared with the 100 measure photos using the dHash of
`prepare_data`: 7 near-copies removed, 0 left. 992 used after 5 exact
duplicates found inside the source datasets.

**Splits:** `prepare_data` drew the splits class after class, in
alphabetical order, from one random generator: adding `hors_sujet` between
cassava and maize would have re-split the maize and tomato photos and
changed the locked test split. `hors_sujet` is now split last
(`src/agritech/data/prepare_data.py`). Checked: the train, validation and
test rows of the 22 crop classes are identical to those of `data_ccmt`
(16,983 / 3,656 / 3,656).

**Retraining, recalibration, measure** (same settings as run1, last layer,
5 epochs, about 35 minutes on a laptop CPU):

| Measure | Before (22 classes) | After (23 classes) |
| --- | --- | --- |
| False diagnoses on the 100 off-topic photos (CA-05: at most 5) | 19 | **3** |
| Off-topic photos answered `off_topic` | 0 | 85 |
| Crop photos right, out of the same 3,656 | 3,049 (83.4 %) | 3,002 (82.1 %) |
| Crop photos answered `hors_sujet` | none | 2 |
| Temperature / threshold | 0.6963 / 0.6547 | 0.6833 / 0.6386 |
| Check half: right among the diagnoses given (rule: at least 90 %) | 91.5 % | **90.8 %** |
| Check half: share of "uncertain" | 19.8 % | 22.1 % |

| Category (25 photos each) | False diagnoses before | False diagnoses after |
| --- | ---: | ---: |
| Soil | 9 | 0 |
| Other plants | 5 | 0 |
| Hands | 4 | 1 |
| Objects | 1 | 2 |

The 3 remaining errors are a screenshot and photos sent through WhatsApp.
`diagnosis.decide` already turned `hors_sujet` into `off_topic`:
`diagnosis.py` and `off_topic.py` did not change. The plan named `train.py`;
the change needed was in `prepare_data.py` (declared in the PR). The new
weights (`runs/f5/best.pt`, SHA-256 `fd710bd87b5c76b0...`) are not deployed:
replacing `weights/best.pt` is left to the team after validation.

## 2. F6: Tanzanian set for H-B

- Maize Imagery Dataset - Tanzania, 2024 version (Mendeley, CC BY 4.0): the
  three archives hold 3,073, 3,052 and 3,231 photos, the numbers of the
  article. SHA-256 of each archive recorded.
- Prepared with `prepare_data`, default settings (15 % validation, 15 %
  test, seed 42): 0 exact duplicate, 0 unreadable photo, 51 near-duplicate
  groups (the largest with 65 photos), each kept in one split.

| Class | Adaptation (train) | Validation | Evaluation (test, locked) |
| --- | ---: | ---: | ---: |
| `maize_healthy` | 2,151 | 456 | 466 |
| `maize_msv` (CCMT: `maize_streak_virus`) | 2,133 | 463 | 456 |
| `maize_mln` (unknown to the model) | 2,262 | 486 | 483 |
| **Total** | **6,546** | **1,405** | **1,405** |

- SHA-256 of the evaluation split recorded; no model run on these photos.
- `docs/data/maize-tanzania.md` had been pushed empty in #66 (F4, file not
  saved before the commit): its content is restored in #102, then completed.

## 3. F7: first call after a pause

- The server log now gives, for each diagnosis, the download and inference
  times next to the total: `in ... ms (download ..., inference ...)`.
- **Laptop:** first inference after start-up 494 ms, after about 18 hours
  without a call 600 ms, against about 30 ms for the following calls.
- **Instance (12 December, previous instance):** first call through Hortest:
  download from Knowledge Flow 1,177 ms, inference 1,519 ms, call log
  3,305 ms (about 0.6 s around the tool).
- **Warm-up at start-up**, tried in three versions on the laptop (first
  inference 149, 126, 125 ms): no measurable gain, not kept.
- **Declared limit:** the server was stopped after the first call on the
  instance, so the following calls, the pauses and the MCP session were not
  measured there; Fred has since moved to a new machine (`fred-precision`).
  The p95 stays under 5 s (3.6 s, sprint 2).

## 4. F8: review of the Diagnosis agent (K6)

Review posted on #96 (20 December):

1. Class name kept exactly as the tool returns it, then the French name of
   the sheet: **yes**.
2. Source with the model and its version: **to be made precise**; suggested
   wording: copy the `source` field of the tool result as it is.
3. Other remarks: empty PR description; photos attached in the chat could
   not be read by the tool in sprint 2 (403); format of the confidence.

## 5. Limits and incidents

- **F5:** soil and other plants are trained on the same datasets as the
  measure photos (different photos, no near-copy): their 0 error is likely
  optimistic. Photos from the field in Benin are not measured yet. Crop
  accuracy goes down by 1.3 points.
- **F7:** measure on the instance stopped after one call; latency shown by
  Fred for that call not noted.
- **Delays:** the PRs were opened after the deadline of Thursday
  17 December, 23:00.
- **Access to Fred:** the instance moved to `fred-precision`; new access
  (hosts file, accounts) set up on 24 December.

## 6. Next (sprint 4)

1. Measure H-B on the Tanzanian set, as planned in `h-b-plan-analyse.md`.
2. Decide with the team whether the 23-class model replaces the current one
   in `weights/`, then measure it on the instance.
3. Redo the measure of F7 on `fred-precision` (following calls, pauses, MCP
   session), with the warm-up as the candidate fix.
4. Measure the tool on photos taken in the field in Benin.

## Cross-validation

| Reviewer | Verdict | Date |
| --- | --- | --- |
| | | |
