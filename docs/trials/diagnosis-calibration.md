# Diagnosis: calibration and "uncertain" threshold (EF-16)

Owner: Fatoumata (team 2). Sprint 2, task F1.

**Rule frozen at J1 (EF-16)**: the "not sure" threshold is set so that the
diagnoses the model gives are right at least 90 % of the time on the
validation split.

**Result: rule met.** On validation photos that were not used to set it, the
diagnoses given are right **91.5 %** of the time; **19.8 %** of the photos get
"uncertain". The locked test split was not opened.

## Method

Script: `src/agritech/diagnosis/calibration.py`, tests in
`tests/diagnosis/test_calibration.py`.

1. **Two halves of the validation split.** `val.csv` is cut in two halves,
   class by class, keeping each near-duplicate group in one half (seed 42).
   The *fit* half sets the values; the *check* half only checks them.
2. **Temperature (fit half).** The raw scores of the model are divided by one
   number, the temperature T, before being turned into probabilities. T is the
   value with the lowest log loss. Dividing all scores by the same number keeps
   their order: the predicted class and the accuracy do not change, only the
   confidences.
3. **Threshold (fit half).** The lowest confidence such that the photos at or
   above it are right at least 90 % of the time. The lowest such value keeps
   the most diagnoses. Below it, `diagnosis.decide` answers `uncertain`.
4. **Check (check half).** Accuracy of the diagnoses given, share of
   `uncertain`, and reliability before and after.

## Values

| Setting | Value |
| --- | --- |
| Temperature T | **0.6963** |
| Threshold ("uncertain" below) | **0.6547** |
| Model | `best.pt`, run1, sha256 `da24a99f6d601c9783289f0ebb83ed6ae2515a284e7f223a49247b67d178b551` |
| Validation photos, fit half / check half | 1,829 / 1,827 |
| `val.csv` sha256 | `8f0c7c591e6972eb…` (full value in `calibration.json`) |
| Date | 1 December 2026 |

These values are saved in `src/agritech/diagnosis/weights/calibration.json`,
next to `best.pt` and out of Git like it (shared on the team Drive).
`classifier.py` reads the file when the server starts.

## Results on the check half

| Measure | Value |
| --- | --- |
| Accuracy on all photos (unchanged by T) | 84.4 % |
| **Right among the diagnoses given** | **91.5 %** (rule: at least 90 %) |
| **Share of "uncertain" answers** | **19.8 %** |
| Calibration error (ECE), before / after | 0.114 / **0.018** |

Out of 100 leaf photos, about 80 get a diagnosis, of which about 73 are right,
and 20 get "uncertain". About half of the "uncertain" photos would have been
diagnosed correctly without the threshold: this is the price of the 90 % rule.

## Reliability curve (check half)

![Reliability before and after calibration](diagnosis-calibration-reliability.svg)

On an honest model, the points lie on the dashed diagonal: when the model says
70 %, it is right 70 % of the time.

| Confidence band | Before: photos | Before: confidence / right | After: photos | After: confidence / right |
| --- | ---: | --- | ---: | --- |
| 0.1 to 0.2 | 10 | 16.9 % / 10.0 % | 3 | 18.1 % / 0.0 % |
| 0.2 to 0.3 | 41 | 26.5 % / 39.0 % | 12 | 26.0 % / 33.3 % |
| 0.3 to 0.4 | 116 | 35.4 % / 56.0 % | 45 | 36.4 % / 35.6 % |
| 0.4 to 0.5 | 170 | 45.1 % / 58.8 % | 88 | 45.9 % / 53.4 % |
| 0.5 to 0.6 | 217 | 55.1 % / 76.0 % | 140 | 54.4 % / 60.7 % |
| 0.6 to 0.7 | 179 | 65.0 % / 82.7 % | 147 | 65.2 % / 69.4 % |
| 0.7 to 0.8 | 227 | 75.2 % / 92.5 % | 170 | 75.1 % / 75.3 % |
| 0.8 to 0.9 | 304 | 85.4 % / 92.8 % | 213 | 85.5 % / 86.4 % |
| 0.9 to 1.0 | 563 | 95.8 % / 98.6 % | 1,009 | 97.4 % / 96.7 % |

Reading:

- **Before**, the model was too modest: when it said 55 %, it was right 76 %
  of the time. Hence T below 1, which raises the confidences.
- **After**, the curve follows the diagonal from 0.6 upwards, where the
  threshold sits. More than half of the photos (1,009 of 1,827) now get a
  confidence of 90 % or more, and these are right 96.7 % of the time.
- Below 0.4 the bands hold few photos (3 to 45), so their points move a lot.
  These photos all get "uncertain" anyway.

## Limits

- **One threshold for all 22 classes.** Hard classes (tomato in particular)
  will get "uncertain" more often than easy ones. Per-class rates are not
  measured yet.
- **CCMT photos only.** On real phone photos, which are larger and taken in
  other conditions, confidences may be less honest. A tomato leaf photographed
  by a team member was given `cassava_mosaic` at 32 % before calibration.
- **The values belong to this model.** Any new training (fine-tuning,
  off-topic class of task F2) needs a new calibration.
- The validation split was also used to choose the best epoch of `run1`; the
  check half still was never used to set T or the threshold.

## Reproduce

```bash
uv sync --group diagnosis
uv run python -m agritech.diagnosis.calibration --data data_ccmt --out-dir runs/calibration
```

`best.pt` must be in `src/agritech/diagnosis/weights/` (see the README there).
The script writes `calibration.json` next to it and, in `runs/calibration/`,
`reliability.csv`, `reliability.svg` and `summary.md`.
