# H-T1: season onset on hand-built series

Owner: Aissata (team 1, Sowing). Sprint 1 plan.

**Done when:** on rainfall series built by hand, the onset date computed by
the code is exact, and the parameters of the criterion can be changed
without touching the code (CA-02).

## Criterion

Sivakumar (1988), *Agricultural and Forest Meteorology* 42(4), 295-305:
from 1 May, the first day where the rain of 3 consecutive days reaches
20 mm, with no dry spell longer than 7 days in the following 30 days. A day
under 1 mm is dry.

Implementation: `src/agritech/sowing/onset.py`. Every value above is a
field of `OnsetCriterion`, filled from the zone profile. Since sprint 2 the
rule is computed by xclim (`rain_season`), as the plan of the `onset_date`
tool asks; the translation of each parameter is in
`src/agritech/sowing/README.md`.

Choices made where the published rule is not explicit:

| Point | Choice | Why |
| --- | --- | --- |
| Reported day | First day of the 3-day window (`first_day_of_window`, option A, confirmed on 2026-11-24); `threshold_day` is available | Date of the first useful rain, the one the farmer sees; avoids advising a late sowing |
| Check period | As xclim defines it: no dry run of 8 days (more than 7) may start in the 33 days from the day the threshold is reached; a day of 1 mm or less is dry. Sprint 1 used a dry run contained in the 30 days from the first day of the window | Computed by the reference library, as the plan asks; same dates on the ten cases, 3 differences out of 1,215 real commune-years (below) |
| Missing day | Adds nothing to a window, counts as dry | Can only delay the onset, never advance it on unobserved rain |
| Negative value | Refused (`ValueError`) | An impossible value is counted and cleaned by the rainfall pipeline, not guessed here |
| End of series | A candidate needs its full check period; otherwise an explicit "incomplete" error, not "no onset" | A season is not declared on incomplete data |

## The ten cases

Tests: `tests/sowing/test_onset.py`. Each expected date was counted by hand
on the sliding windows; the count is recalled above each case in the test
file. The series mimic three real seasons of our CHIRPS v3 data:

| Season | Total | Rain days | Longest dry spell |
| --- | --- | --- | --- |
| Kandi 1999 | 1,108 mm | 130 | 7 days |
| Karimama 1983 | 663 mm | 101 | 12 days |
| Ouake 2003 | 1,732 mm | 193 | 3 days |

| Case | What it catches | Expected |
| --- | --- | --- |
| S01 | Reference season; a code reporting the threshold day answers 25 May | 23 May |
| S02 | Window starting the day before the rain, 20.4 mm: rejects `> 20` and rounding | 19 May |
| S03 | Same trap, 20.3 mm | 9 May |
| S04 | False start: three candidates rejected by a 12-day dry spell | 28 May |
| S05 | Dry spell of exactly 7 days: `<= 7`, not `< 7` | 1 May |
| S06 | Dense monsoon, immediate onset | 1 May |
| S07 | Never 20 mm in 3 days: the code must answer "no onset" | none |
| S08 | Two rains 4 days apart are not consecutive | 25 May |
| S09 | 0.5 mm days count as dry | 1 May |
| S10 | Missing day inside the check period | 3 May |

Further tests change one parameter at a time (reported day, tolerated dry
spell, threshold) and check that the date moves as counted by hand, and
that a leap year gives calendar dates.

## Sprint 2: computed by xclim

Sprint 1 left xclim out (heavy dependencies, a dry-spell count rewritten by
hand). The sprint 2 plan asks for it in the `onset_date` tool: xclim 1.0.1
`rain_season` now computes the onset, and the ten series are its tests
(`tests/sowing/test_onset_reference_cases.py`, 10 / 10).

On the real data (CHIRPS 1981-2025, 27 communes, 1,215 commune-years), the
xclim dates were compared with the sprint 1 hand-written rule on
2026-11-28. They agree on 1,212; the 3 differences come from the edge of
the check period:

| Commune, year | xclim | Sprint 1 rule | Why |
| --- | --- | --- | --- |
| Kobli 1996 | 1996-06-23 | 1996-05-18 | for 18 May, a 9-day dry run starts on day 25; the sprint 1 period stopped on day 29 and saw 5 of its days |
| Pehunco 2008 | 2008-05-03 | 2008-05-14 | the 8-day dry run of 4-11 May starts on the threshold day of the 2 May window, which xclim rejects; for the 3 May window it starts the day before the threshold day, so xclim counts 7 days. The sprint 1 rule counted all 8 for both windows |
| Parakou 2024 | 2024-06-14 | 2024-05-06 | for 6 May, a 10-day dry run starts on day 26; the sprint 1 period stopped on day 29 and saw 4 of its days |

Counting a day of exactly 1.0 mm as dry (xclim) or wet (profile wording)
changes no date over the 45 years.

## Verdict

| Question | Answer |
| --- | --- |
| Ten hand-counted dates found by the code | 10 / 10 |
| Parameters changed without touching the code | yes, through `OnsetCriterion` |
| H-T1 | succeeded on hand-built series, with our code (sprint 1) and with xclim (sprint 2) |
| Real series | 1,215 commune-years computed, an onset every year; Kandi 1999 checked by hand (23 May) |
