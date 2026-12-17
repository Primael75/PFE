# H-A: analysis plan, written before any measurement

Owner: Aissata (team 1). Sprint 3, task A6. Measurement as soon as this plan
is merged, ahead of sprint 5.

**Hypothesis H-A (specification, CA-03):** "Le risque de faux départ
calculé sur 1981-2010 prévoit la fréquence observée sur 2011-2025, mieux
qu'une fenêtre fixe". **Refuted if** (specification): "écart au-delà du seuil
J1, ou pas meilleur que la fenêtre fixe".

**False start, as measured here:** a sowing followed, within the 30 days
after it, by a dry run of more than 7 days, which kills the seedlings and
forces a second sowing. It is the risk that `sowing_window` returns for each
date of the window. **Threshold frozen at J1**
(`docs/sprints/s1/compte-rendu-j1.md`): mean gap of 10 percentage points or
less per commune between the risk computed on 1981-2010 and the frequency
observed on 2011-2025, and better than the fixed window.

**Why a plan first (ENF-12):** the metric, the fixed window, the verdict rules
and the data are fixed here and merged before any risk is computed on
2011-2025. They are not changed after seeing the results. Any deviation is
written in the result note, with its reason, before the analysis is redone.

**What was already seen of 2011-2025:** the rainfall of these years was read
for the quality checks of the data (`docs/data/chirps.md`) and for the
onset dates of H-T1 and A1 (`docs/trials/ht1-onset.md`). No dry-spell risk
and no sowing window has been computed on these years.

## Data

| Item | Choice |
| --- | --- |
| Rainfall | CHIRPS v3 daily, mean per commune (`scripts/chirps_by_commune.py`), 27 communes of zone A, 1981-2025 (`docs/data/chirps.md`) |
| Calibration years | **1981-2010** (30 years): the only years used to compute windows and risks, as in the tool |
| Test years | **2011-2025** (15 years): used once, for the verdict |
| Rules | Zone profile `config/zones/zone-a.yaml` and code of `src/agritech/sowing/` at commit `e5b2787` of `pre-integration`: Sivakumar (1988) and ANACIM at 20 mm, end percentile 75, risk over 30 days, dry run of more than 7 days, dry day below 1 mm |

**Locking the test years:** before any measurement, the rainfall CSV of the 27
communes is written once, made read-only, and its SHA-256 and row count are
recorded in `docs/data/chirps.md`. The measurement script checks this
SHA-256 before it reads the file.

## What is compared

### Predicted risk

For each commune and each date of its window (every day from the start to
the end, as `sowing_window` returns them), the risk computed on 1981-2010:
share of the 30 years with a dry run of more than 7 days in the 30 days from
that date. These are the risks of the tool, unchanged.

### Observed frequency

For the same commune and the same date, the same rule applied to the 15 test
years: share of 2011-2025 years with a dry run of more than 7 days in the 30
days from that date. One year out of 15 is 6.7 points.

### Fixed window (reference)

The advice that does not depend on the commune: **one window and one risk per
date for every commune of the zone**, computed on the same calibration years.
The rule holds for any zone profile; only its result depends on the zone.

- **Dates:** the median start and the median end of the commune windows of the
  zone over the calibration years (nearest rank, as the tool).
- **Risk of each date:** the zone risk over the calibration years, that is the
  share of all commune-years with a dry run longer than the profile allows in
  the risk period from that date.

For zone A, from the windows of `src/agritech/sowing/README.md` (1981-2010):
**05-07 to 05-18**, and the risk of each date over 810 commune-years
(27 x 30).

This definition is a proposal: the specification and the J1 review name the
comparison with a fixed window, but neither defines the window itself. **To be confirmed by Kadidiatou when
this plan is merged.** A published agricultural calendar was not chosen: none
was found with a citable source for northern Benin, and such calendars differ
from one country to another, while this rule is computed the same way in
every zone. If one is given before the measurement, it is added as a second
fixed window, reported apart.

## Metric

**Gap of a commune:** mean, over the dates of the window, of the absolute
difference between the predicted risk and the observed frequency, in
percentage points.

**Zone gap:** mean of the 27 commune gaps, each commune counting the same.
The verdict is on the zone gap; the J1 words "per commune" are read as "a gap
computed for each commune, then averaged over the zone" (team decision,
December 2026). Every commune gap is reported: with 15 test years, one or two
communes out of 27 above 10 points are expected by chance alone, so a rule
on each commune would refute a sound method.

Both are computed twice:

- **G-commune:** windows and risks of `sowing_window` (each commune its own
  window and its own risks);
- **G-fixed:** the fixed window, its zone risk as the prediction, against the
  frequency observed in each commune on the dates 05-07 to 05-18.

**Interval:** 95 % confidence interval by bootstrap on the test years (2,000
resamples, seed 42). A resample draws 15 years from 2011-2025 with
replacement, the same years for every commune, since one dry year is dry over
the whole zone. The calibration years are not resampled: the prediction is
the tool's, fixed.

## Thresholds and verdict

**Part 1, the risk says how often sowing fails (J1 threshold):**

| Result of G-commune | Verdict |
| --- | --- |
| Upper bound of the interval at or below 10 points | holds |
| Lower bound of the interval above 10 points | **refuted** |
| Interval containing 10 points | not conclusive; the point value is reported |

**Part 2, better than the fixed window:** difference G-commune minus
G-fixed, with a 95 % interval by paired bootstrap (the same resampled years
for both).

| Result | Verdict |
| --- | --- |
| Upper bound of the difference below 0 | better than the fixed window |
| Lower bound of the difference above 0 | **refuted: worse than the fixed window** |
| Interval containing 0 | **refuted: not better** (the J1 criterion asks for better) |

H-A holds only if part 1 holds and part 2 says "better".

## Also reported, whatever the result

- The gap of each of the 27 communes for both windows, and the number of
  communes above 10 points.
- The observed frequency of failure (2011-2025) when sowing in the commune
  window and in the fixed window: the outcome that matters to a farmer.
- Coverage of the window end: share of the test commune-years whose
  Sivakumar onset falls on or before the end of the commune window. The rule
  aims at 3 years out of 4 (75th percentile); the observed share is reported
  with its interval.
- The years 2011-2025 with no onset, if any, by commune.
- The SHA-256 of the rainfall file, the commit of the code and of the
  profile, and every deviation from this plan, with its reason.

## Known risks

- **Small test sample:** 15 years give observed frequencies in steps of 6.7
  points. Sampling alone makes gaps of about 4 to 6 points for a risk of 5 to
  10 %, so a miscalibration smaller than that cannot be seen.
- **Low risks are easy to match:** most window risks are 0 to 7 %; a risk of
  0 % matched by an observed 0 % counts as a perfect answer. The observed
  failure frequency is reported for this reason.
- **Neighbouring communes are not independent:** they share the same rainy
  years, so 27 communes do not give 27 independent tests; hence the
  bootstrap on years, not on communes.
- **Climate change:** if 2011-2025 is drier or wetter than 1981-2010, the gap
  measures that change as much as the method. The mean annual rainfall of
  both periods is reported.
- **The fixed window comes from the commune windows** of the same years: it
  removes the local information, nothing else. It is not the advice of an
  extension service.
- **CHIRPS is a satellite and station estimate**, not a rain gauge in each
  commune: both periods share its errors.

## Applying the plan to another zone

The plan is written for zone A, but nothing in it is specific to zone A:
the rules come from the zone profile (onset criteria, risk period, dry run,
reference years), the fixed window is computed from the zone's own commune
windows, and the threshold is the J1 one. For zone B (Niger), the same
measurement runs with `config/zones/zone-b.yaml`, with its own locked test
file and its own result note. Limits for other places:

- **Two rainy seasons** (south of Benin, for example): one search window a
  year does not fit; such a zone needs a profile with two seasons first.
- **Rainfall source:** CHIRPS covers 50° S to 50° N only.
- **Years:** the calibration needs 30 years and the test years must come
  after them; CHIRPS starts in 1981.
- **Onset criteria** come from West Africa (Sivakumar, ANACIM): another
  region puts its own published criteria in its profile.

## Steps and owners

| Step | When | Who |
| --- | --- | --- |
| This plan merged, fixed window confirmed | sprint 3 | Aissata, Kadidiatou |
| Rainfall CSV written and locked, SHA-256 and row count in `docs/data/chirps.md` | after the merge, before any measurement | Aissata |
| Measurement script `scripts/measure_h_a.py`, tested on 1981-2010 only | after the merge | Aissata |
| Measurement and result note `docs/trials/h-a-result.md` | after the merge, ahead of sprint 5 | Aissata |
