# Sprint 2 delivery: Fatoumata

| | |
| --- | --- |
| Team | 2, Diagnosis |
| Role | Person A: photo diagnosis model and tool |
| Date | 5 December 2026 |
| Scope | Ghana (CCMT, 4 crops, 22 classes); Tanzania for the H-B plan only |
| Validation | Kadidiatou |
| Pull requests | F1: #42 `feat/diagnosis-calibration` (merged); F2: #54 `feat/diagnosis-off-topic` (merged); F3: #63 `feat/diagnose-photo-real-input` (ready for review); F4: #66 `docs/h-b-analysis-plan` (merged) |

## Summary

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| F1: calibration and "uncertain" threshold (EF-16) | Done, merged | Given diagnoses right 91.5 % (rule: at least 90 %), 19.8 % "uncertain", calibration error 0.114 to 0.018 | `docs/trials/diagnosis-calibration.md`, #42 |
| F2: 100 off-topic photos (CA-05) | Done, merged; CA-05 not met | 19 false diagnoses out of 100 with the threshold alone (limit: 5) | `docs/data/off-topic-images.md`, `docs/trials/diagnosis-off-topic.md`, #54 |
| F3: `diagnose_photo` on the real photo of Fred, H-T2 on the instance (EF-15, EF-16) | Done, waiting for review | 20 photos imported in Fred diagnosed through an agent; H-T2 on the instance: median 0.49 s, p95 3.6 s, under 5 s | `docs/trials/ht2-diagnosis-time.md`, `docs/trials/h-t4-option-a.md`, #63 |
| F4: H-B analysis plan, reduced version (cut 3) | Done, merged | One country (Tanzania, 2024 dataset, CC BY 4.0), 2 common classes, threshold 80 % proposed | `docs/trials/h-b-plan-analyse.md`, `docs/data/maize-tanzania.md`, #66 |

## 1. F1: calibration and "uncertain" threshold

**Rule frozen at J1 (EF-16):** the diagnoses given are right at least 90 %
of the time on the validation split.

- `src/agritech/diagnosis/calibration.py`, 13 tests without PyTorch.
- The validation split is cut in two halves, per class, near-duplicate
  groups kept whole. The temperature and the threshold are set on one half
  and checked on the other. The test split is never opened.
- `calibration.json` sits next to `best.pt`, out of Git, on the team Drive;
  `classifier.py` reads it when the server starts.

| Measure (check half, 1,827 photos) | Value |
| --- | --- |
| Temperature / threshold | 0.6963 / 0.6547 |
| Right among the diagnoses given | **91.5 %** |
| Share of "uncertain" answers | 19.8 % |
| Calibration error (ECE), before / after | 0.114 / 0.018 |
| Accuracy on all photos (unchanged by the temperature) | 84.4 % |

The model was too modest before calibration (label smoothing and
augmentation): when it said 55 %, it was right 76 % of the time.

## 2. F2: off-topic photos

- **100 photos**, 25 per category: soil (SoilClass), other plants (A
  Database of Leaf Images, groundnut leaf dataset), hands and objects
  (photos by a team member). All under CC BY 4.0. Fingerprint of the set
  recorded.
- **Rejected sources:** PlantDoc (photos collected on the web, several from
  paid image banks), MangoLeafBD (non-commercial licence).
- `src/agritech/diagnosis/off_topic.py`: each photo goes through the same
  path as the tool. Added beyond the sprint plan, to repeat the count.

| Category | False diagnoses / 25 |
| --- | ---: |
| Soil | 9 (mostly `cashew_gumosis`) |
| Other plants | 5 (mostly cassava classes) |
| Hands | 4 |
| Objects | 1 |
| **Total** | **19 / 100** (CA-05: at most 5) |

The model is wrong with confidence (0.66 to 0.96) on soil and unknown
leaves: the threshold cannot fix it. **Next step:** an off-topic class,
trained on other photos than these 100, then a new calibration.

## 3. F3: `diagnose_photo` on the real photo of Fred

**Already in place, no change:** the tool receives the document uid, reads
the photo from Knowledge Flow on behalf of the caller, reads
`calibration.json`, and turns a `hors_sujet` class into `off_topic`.

**Changed:**

- The source of every answer gives the model and its version:
  `Agritech diagnosis model (best.pt da24a99f, 22 classes, calibrated 2026-12-01)`,
  or `not calibrated` when `calibration.json` is missing.
- A test for each answer type of the tool: disease, `uncertain`, `off_topic`.
- Brick README and H-T2 note updated; H-T2 read on the server tool (sprint 1
  review, item 5).

**A photo imported in Fred is diagnosed:** done by Messan on 3 December
(option A, M1): `raw_content` answered 200, the agent called the tool,
answer `cassava_brown_spot` (0.98).

| H-T2 measure | Value |
| --- | --- |
| Local, photo folder, 20 validation photos, with calibration | median 0.026 s, **p95 0.028 s**, max 0.028 s; model load 4.2 s at startup |
| Answers of the local measure | 17 diagnoses (16 right), 3 `uncertain` |
| **On the instance, from Fred, 20 photos** (5 December, test agent Hortest, photos imported in the team resources) | median 0.491 s, **p95 3.6 s**, max 4.3 s: **under 5 s** |
| Answers on the instance | 16 right, 1 wrong, 3 `uncertain`: the same as the local measure |
| Source in the tool result, on the instance | `Agritech diagnosis model (best.pt da24a99f, 22 classes, calibrated 2026-12-01)` |

**Names in the sprint plan:** `tool.py`, `test_tool.py` and
`h-t2-latence-diagnostic.md` do not exist; `mcp_server.py`,
`test_diagnosis.py` and `ht2-diagnosis-time.md` were completed instead.

## 4. F4: H-B analysis plan

- **Dataset:** Maize Imagery Dataset - Tanzania, 2024 version (Mendeley,
  CC BY 4.0). The 2023 version cited in the specification states no licence
  for its data.
- **Common classes:** Healthy and maize streak virus; MLN, unknown to the
  model, reported apart.
- **Fixed in advance:** splits (15 % locked for evaluation), metric
  (balanced accuracy, 95 % interval), threshold (**80 %, proposed, to be
  confirmed**), refutation criteria, a light retraining set in advance, what
  is reported whatever the result.
- H-B written back in the J1 review (amendment after the decisions);
  dataset added to `ht3-licences.md`.
- **Not done in sprint 2:** download (about 7 GB) and preparation of the
  Tanzanian set, moved to sprint 3, before any measurement.

## 5. Limits and incidents

- **Off-topic photos:** CA-05 not met with the threshold alone.
- **First call after a pause: 2.7 to 4.3 s** on the instance (7 s in the
  option A trial), against 0.3 to 1.2 s for the following calls. Under 5 s,
  but close. The model loads when the server starts, so the extra time comes
  from elsewhere (first download from Knowledge Flow, MCP session): to
  measure apart in sprint 3.
- **The agent translated the class names** in its answer, although its
  instructions ask it to return the tool's result unchanged: to handle in
  the Diagnosis agent of sprint 3.
- **Not measured on the instance:** the machine's specifications, the model
  load time, and the photo-folder measure.
- **One threshold for 22 classes:** tomato, the weakest crop, gets
  "uncertain" more often. Per-class rates are not measured yet.
- **CCMT photos only** for the scores; real phone photos from Benin are not
  measured yet.
- **Delays:** F1 was planned in week 1 and was done in week 2; the PRs of F3
  and F4 were opened after the deadline of Thursday 3 December, 23:00.
- **PR of F2:** first opened from the wrong branch (#47, `pre-integration`
  to `main`); replaced by Kadidiatou with #54.

## 6. Next (sprint 3)

1. Follow the review of #63 (F3).
2. Off-topic class: training photos distinct from the 100, retraining, new
   calibration, measure again on the same 100 photos.
3. Download and prepare the Tanzanian set, record its counts and SHA-256
   (H-B measurement in sprint 4).
4. The Diagnosis agent must find the uid of an imported photo itself (today
   it is given in the prompt).

## Cross-validation

| Reviewer | Verdict | Date |
| --- | --- | --- |
| | | |