# Diagnosis: off-topic photos (EF-16, CA-05)

Owner: Fatoumata (team 2). Sprint 2, task F2.

**Rule frozen at J1 (CA-05)**: at most 5 false diagnoses on 100 off-topic
photos. A false diagnosis is a disease name given to a photo that is not a
leaf of the 4 crops; "uncertain" and "off_topic" are right answers.

**Result: not met with the threshold alone.** 19 false diagnoses on 100
photos. The next step is an off-topic class (see "Next step").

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

## Next step: an off-topic class

`diagnosis.decide` already turns a class named `hors_sujet` into `off_topic`.
Proposed for sprint 3:

1. Collect off-topic **training** photos, distinct from these 100: SoilClass
   `train_data`, other photos from the team, with a compatible licence.
2. Retrain the last layer with 23 classes.
3. Recalibrate (F1), since the model changes.
4. Measure again on these same 100 photos, and measure the effect on crop
   photos (accuracy and share of "uncertain" on the validation split).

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