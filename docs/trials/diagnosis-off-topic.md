# Diagnosis: off-topic photos (EF-16, CA-05)

Owner: Fatoumata (team 2). Sprint 2, task F2; sprint 3, task F5.

**Rule frozen at J1 (CA-05)**: at most 5 false diagnoses on 100 off-topic
photos. A false diagnosis is a disease name given to a photo that is not a
leaf of the 4 crops; "uncertain" and "off_topic" are right answers.

**Result (25 December 2026, task F5): met.** With a trained class
`hors_sujet`, 3 false diagnoses on the same 100 photos, against 19 with the
threshold alone in sprint 2 (see "Sprint 3: off-topic class").

## Method

- **Photos**: 100 off-topic photos, 25 per category (soil, hand, object,
  other plant), described in `docs/data/off-topic-images.md`. They only
  measure: nothing was trained or tuned on them.
- **Method tested: the threshold of F1, without retraining.** The model and
  its calibration are those of `docs/trials/diagnosis-calibration.md`
  (`best.pt` of run1, temperature 0.6963, threshold 0.6547). Below the
  threshold, the tool answers "uncertain". The model has no off-topic class
  yet, so it can never answer "off_topic".
- **Same path as the tool**: each photo goes through `TorchClassifier`
  (preprocessing, model, temperature) and `diagnosis.decide`, as in
  `diagnose_photo`. Script: `src/agritech/diagnosis/off_topic.py`.

## Results (2 December 2026)

| Category | Photos | False diagnoses | Uncertain | Off-topic | Unreadable |
| --- | ---: | ---: | ---: | ---: | ---: |
| hand | 25 | 4 | 21 | 0 | 0 |
| object | 25 | 1 | 24 | 0 | 0 |
| other_plant | 25 | 5 | 20 | 0 | 0 |
| soil | 25 | 9 | 16 | 0 | 0 |
| **Total** | **100** | **19** | **81** | **0** | **0** |

CA-05: at most 5 false diagnoses. **Met: no.**

### Photos given a disease name

| Photo | Answer | Confidence |
| --- | --- | ---: |
| `hand/Capture d'écran 2026-12-01 171408.png` | maize_fall_armyworm | 0.858 |
| `hand/Capture d'écran 2026-12-01 171537.png` | maize_fall_armyworm | 0.733 |
| `hand/Capture d'écran 2026-12-01 171658.png` | cashew_gumosis | 0.674 |
| `hand/WhatsApp Image 2026-12-01 at 13.26.09 (2).jpeg` | maize_fall_armyworm | 0.834 |
| `object/WhatsApp Image 2026-12-01 at 13.09.59 (2).jpeg` | maize_fall_armyworm | 0.657 |
| `other_plant/0002_0219.JPG` | cassava_healthy | 0.958 |
| `other_plant/0003_0007.JPG` | maize_healthy | 0.781 |
| `other_plant/0003_0174.JPG` | cassava_healthy | 0.655 |
| `other_plant/0006_0093.JPG` | cassava_mosaic | 0.728 |
| `other_plant/0013_0002.JPG` | cassava_healthy | 0.955 |
| `soil/type2_IMG20231122151001.jpg` | maize_leaf_blight | 0.747 |
| `soil/type3_IMG_20231122_150539.jpg` | cashew_gumosis | 0.768 |
| `soil/type3_IMG_20231122_150544.jpg` | cashew_gumosis | 0.702 |
| `soil/type3_IMG_20231122_150556.jpg` | cashew_gumosis | 0.697 |
| `soil/type3_IMG_20231122_150622.jpg` | cashew_gumosis | 0.872 |
| `soil/type3_IMG_20231122_151940.jpg` | cashew_gumosis | 0.720 |
| `soil/type4_20231122_145509.jpg` | cashew_gumosis | 0.769 |
| `soil/type4_20231122_145511.jpg` | cashew_gumosis | 0.679 |
| `soil/type5_20231122_151821.jpg` | maize_leaf_blight | 0.682 |

### Reading

- **Objects**: the threshold works (1 false diagnosis out of 25).
- **Soil**: 9 errors, 7 of them `cashew_gumosis`, mostly on soil types 3 and
  4. Gummosis photos show brown gum on cashew bark, close to brown soil for
  the model.
- **Other plants**: 5 errors, 4 of them a cassava class, up to 96 %
  confidence: an unknown healthy leaf looks like a cassava leaf to a model
  that only knows 4 crops.
- **Hands**: 4 errors, 3 of them `maize_fall_armyworm`.
- **Why the threshold cannot fix it**: the false diagnoses have confidences
  from 0.66 to 0.96. Raising the threshold to remove them would turn most of
  the real leaf photos into "uncertain". The model does not hesitate on these
  photos: it is wrong with confidence. It must learn what an off-topic photo
  is.

## Effect on crop photos

None: the method uses the F1 threshold unchanged. On the check half of the
validation split, 19.8 % of crop photos get "uncertain" and the diagnoses
given are right 91.5 % of the time (`diagnosis-calibration.md`).

## Sprint 3: off-topic class (task F5)

**Method.** The model learns a 23rd class, `hors_sujet`, from 992 training
photos distinct from these 100 (`docs/data/off-topic-training.md`: 997
gathered, 5 exact duplicates removed by `prepare_data`). The splits come from
`prepare_data --ood-dir downloads/off-topic-train --ood-holdout-dir
downloads/off-topic`; `hors_sujet` is split last, and the train, validation
and test rows of the 22 crop classes were checked identical to those of
`data_ccmt` (16,983 / 3,656 / 3,656). The last layer was retrained with the
settings of run1 (5 epochs, learning rate 0.001, batch 32, 224 x 224,
seed 42), then recalibrated (`diagnosis-calibration.md`): temperature
0.6833, threshold 0.6386. Measured with `off_topic.py`, same path as the
tool. Photo set SHA-256: `669d081d796e4587...`, the one frozen in sprint 2.
`diagnosis.decide` turns the class `hors_sujet` into `off_topic`;
`off_topic.py` did not need to change.

| Category | Sprint 2: false / uncertain / off-topic | Sprint 3: false / uncertain / off-topic |
| --- | --- | --- |
| hand | 4 / 21 / 0 | 1 / 4 / 20 |
| object | 1 / 24 / 0 | 2 / 8 / 15 |
| other_plant | 5 / 20 / 0 | 0 / 0 / 25 |
| soil | 9 / 16 / 0 | 0 / 0 / 25 |
| **Total** | **19 / 81 / 0** | **3 / 12 / 85** |

CA-05: at most 5 false diagnoses. **Met: yes (3).**

Photos still given a disease name:

| Photo | Answer | Confidence |
| --- | --- | ---: |
| `hand/Capture d'écran 2026-12-01 171408.png` | maize_fall_armyworm | 0.821 |
| `object/Capture d'écran 2026-12-01 170913.png` | cashew_anthracnose | 0.690 |
| `object/WhatsApp Image 2026-12-01 at 13.09.59 (2).jpeg` | maize_fall_armyworm | 0.740 |

**Effect on crop photos (validation split, `evaluate.py`).**

| | Sprint 2 model (22 classes) | Sprint 3 model (23 classes) |
| --- | --- | --- |
| Crop photos right, out of the same 3,656 | 3,049 (83.4 %) | 3,002 (82.1 %) |
| Crop photos answered `hors_sujet` | none (no such class) | 2 |
| Check half: right among the diagnoses given | 91.5 % | 90.8 % (J1 rule: at least 90 %) |
| Check half: share of "uncertain" | 19.8 % | 22.1 % |

The sprint 3 check half also holds `hors_sujet` photos, so its two last rows
are close but not the same measure as in sprint 2.

**Reading.**

- The tool now answers `off_topic` on 85 photos out of 100; in sprint 2 it
  avoided errors mostly by answering "uncertain".
- The three remaining errors are a screenshot and photos sent through
  WhatsApp; two of them were already errors in sprint 2.
- Soil and other plants: 0 errors, but their training photos come from the
  same datasets as the measure photos (SoilClass, A Database of Leaf Images,
  groundnut), with the same cameras and backgrounds: the model may have
  learned the style of these datasets. Hands and objects, trained on other
  sources (HandGesture-5G, CORe50) than the team photos measured here, are
  the fairer test, and hold the three errors.
- Cost on crop photos: 1.3 points of accuracy (47 photos), 2 of them
  answered `hors_sujet`, and a little more "uncertain".
- The locked test split was not opened.
- The new weights are in `runs/f5/` (SHA-256 `fd710bd87b5c76b0...`), out of
  Git. They are not yet the model of the tool (`weights/best.pt`): replacing
  them is left to the team after validation.
- Still to measure: photos taken in the field in Benin.

Reproduce (sprint 3):

```bash
uv run python -m agritech.data.prepare_data --root <CCMT raw data> --out <data_f5> \
  --ood-dir downloads/off-topic-train --ood-holdout-dir downloads/off-topic
uv run python -m agritech.diagnosis.train --data <data_f5> --out runs/f5 \
  --epochs-head 5 --epochs-ft 0 --lr-head 0.001 --batch 32 --img 224 --seed 42
uv run python -m agritech.diagnosis.calibration --data <data_f5> \
  --model runs/f5/best.pt --out-dir runs/calibration-f5
uv run python -m agritech.diagnosis.off_topic --images downloads/off-topic \
  --model runs/f5/best.pt --out-dir runs/off-topic-f5
```

## History

A preliminary run on 87 photos (1 December) gave 20 false diagnoses. Its 25
"other plant" photos came from PlantDoc; they were all replaced for a licence
reason (see `docs/data/off-topic-images.md`), before the final measurement.

## Reproduce

```bash
uv run python -m agritech.diagnosis.off_topic --images downloads/off-topic --out-dir runs/off-topic
```

Requires `best.pt` and `calibration.json` in `src/agritech/diagnosis/weights/`
and the 100 photos in `downloads/off-topic/` (fingerprint in
`docs/data/off-topic-images.md`).