# H-B: analysis plan, written before any measurement

Owner: Fatoumata (team 2). Sprint 2, task F4. Measurement in sprint 4.

**Hypothesis H-B (specification):** a diagnosis model trained in one country
stays reliable enough on the classes it shares with another country, and a
light retraining reduces the gap. **Refuted if** the performance outside the
training country is below the J1 threshold, or if the retraining brings no
gain.

**Reduced version (cut 3, sprint 2 plan):** one country outside Ghana,
Tanzania, instead of two. The J1 review had dropped H-B and EF-17 (decision
3); this plan brings H-B back in this reduced form.

**Why a plan first (ENF-12):** the metric, the threshold and the refutation
criterion are fixed here and merged before any photo of Tanzania goes
through the model. They are not changed after seeing the results. Any
deviation is written in the result note, with its reason, before the
analysis is redone.

## Data

| Item | Choice |
| --- | --- |
| Training country | Ghana: CCMT, model `best.pt` of run1 (SHA-256 `da24a99f...`), calibration of F1 |
| Country outside | Tanzania: *Maize Imagery Dataset - Tanzania*, 2024 version (Mendeley Data, CC BY 4.0), see `docs/data/maize-tanzania.md` |
| Why the 2024 version | Licence checked (CC BY 4.0); smartphone photos at full resolution, close to real use. The 2023 version cited in the specification (Harvard Dataverse) states no licence for the data in its article |

### Common classes

| Tanzania | CCMT class | Used for H-B |
| --- | --- | --- |
| Healthy | `maize_healthy` | yes |
| MSV (maize streak virus) | `maize_streak_virus` | yes |
| MLN (maize lethal necrosis) | none | no: reported apart (see "Also reported") |

Only 2 of the 22 classes of the model are common. The other 20 classes stay
possible answers: a Tanzanian healthy leaf answered `maize_leaf_spot` or
`cassava_healthy` is a wrong answer.

### Splits

The Tanzanian photos are prepared with the same pipeline as CCMT
(`agritech.data.prepare_data`): exact duplicates removed, near-duplicate
groups kept in one split, split per class 70 / 15 / 15 with seed 42.

| Split | Share | Use |
| --- | --- | --- |
| Adaptation | 70 % | light retraining only |
| Control | 15 % | checks during the retraining; never used for the verdict |
| **Evaluation** | 15 % | **the verdict**. Locked like the CCMT test split: read-only file, SHA-256 recorded in the data sheet before any measurement, read once |

Expected size of the evaluation split: about 460 photos per common class
(15 % of 3,073 Healthy and 3,052 MSV, before duplicate removal). The exact
counts are recorded in `docs/data/maize-tanzania.md` when the splits are
made, before any measurement.

## Measurements (sprint 4)

**M1, model as it is.** `best.pt` of run1, unchanged, on the evaluation
split, Healthy and MSV photos.

**M2, after a light retraining.** Starting from `best.pt` of run1, the last
layer only is trained again, for 3 epochs, on the CCMT training split plus
the Tanzanian adaptation split (Healthy and MSV, under their CCMT class
names), with the run1 settings (learning rate 1e-3, batch 32, class weights,
label smoothing 0.05, seed 42). The number of epochs is fixed here, so that
nothing is chosen on the evaluation split. Then the same measurement as M1.

## Metric

**Primary metric: balanced accuracy on the two common classes**, that is the
mean of the two recalls:

- recall Healthy = share of Tanzanian healthy photos answered `maize_healthy`;
- recall MSV = share of Tanzanian MSV photos answered `maize_streak_virus`.

The answer is the most likely class of the model, without the "uncertain"
threshold, as for the accuracy of CA-05. Balanced accuracy gives each class
the same weight whatever its number of photos.

**Interval:** 95 % confidence interval by bootstrap on the evaluation photos
(2,000 resamples, seed 42), resampling within each class.

**Reference in the training country:** the same metric on the CCMT
validation split for these two classes: recall 0.968 (`maize_healthy`, 31
photos) and 0.927 (`maize_streak_virus`, 138 photos), balanced accuracy
0.9475 (`src/agritech/diagnosis/README.md`). The CCMT test split stays locked
for the final score.

## Threshold and verdict

**Threshold: 80 % balanced accuracy**, the J1 threshold of CA-05 for the
training country. The J1 review froze no threshold for H-B, since H-B was
then out of scope: **this threshold is a proposal, to be confirmed by
Kadidiatou when this plan is merged.**

**Part 1, reliability outside the country (M1):**

| Result of M1 | Verdict |
| --- | --- |
| Lower bound of the interval at or above 80 % | holds |
| Upper bound of the interval below 80 % | **refuted** |
| Interval containing 80 % | not conclusive; the point value is reported |

**Part 2, gain of the light retraining (M2 minus M1):** difference of
balanced accuracy, with a 95 % interval by paired bootstrap (the same photos
resampled for both models, 2,000 resamples, seed 42).

| Result | Verdict |
| --- | --- |
| Lower bound of the difference above 0 | gain |
| Interval containing 0, or below 0 | **refuted: no gain** |

**Side effect checked:** the accuracy of the retrained model on the CCMT
validation split must not drop by more than 2 points against run1 (0.834).
If it does, it is reported as a cost of the retraining.

## Also reported, whatever the result

- The two recalls, the balanced accuracy and their intervals, for M1 and M2.
- The confusion: which classes the model gives to Tanzanian photos (another
  maize disease, another crop).
- With the F1 calibration: the share of "uncertain" answers and the accuracy
  of the diagnoses given, on the common classes.
- MLN photos of the evaluation split, a disease the model does not know: the
  share answered "uncertain" against the share given a disease name.
- The photo sizes of both countries, the dataset version, the SHA-256 of the
  evaluation split and of the models, and the commit of the code.
- Every deviation from this plan, with its reason.

## Known risks

- **`maize_healthy` is the weakest CCMT class**: 142 training photos,
  precision 0.625 on the validation split. A low recall on Tanzanian healthy
  leaves may come from this class as much as from the country.
- **Different photos**: CCMT 400 x 400 squares; Tanzania 2024 full-resolution
  iPhone photos. Part of a gap may come from the camera, not from the
  country.
- **Labels**: the Tanzanian labels come from the authors (field collection
  checked at TARI, Arusha). They are not checked again here.
- **Two classes only**: the result says nothing about the other 20 classes.

## Steps and owners

| Step | When | Who |
| --- | --- | --- |
| This plan merged, threshold confirmed | sprint 2 | Fatoumata, Kadidiatou |
| H-B written back in the review notes (reduced version) | sprint 2 | Fatoumata, Messan |
| Download HEALTHY.zip, MSV.zip, MLN.zip; prepare and lock the splits; counts and SHA-256 in the data sheet | sprint 3, before any measurement | Fatoumata |
| M1, M2, result note `docs/trials/h-b-result.md` | sprint 4 | Fatoumata |