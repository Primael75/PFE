# Sprint 2 delivery: Aissata

| | |
| --- | --- |
| Team | 1, Sowing |
| Role | First Sowing MCP tools (onset date, sowing window); review of the weather tool and of the EcoCrop parameters |
| Date | 5 December 2026 |
| Scope | Tasks A1 (PFE-26), A2 (PFE-27) and the review task AR (K3, KD3); zone A, 27 communes |
| Pull requests | Towards `pre-integration`: #38 `onset_date` (A1), merged; #73 `sowing_window` (A2), in validation; #64 soil pH from EcoCrop (AR), draft until #46; reviews of #39 and #46 (https://github.com/Primael75/PFE/pulls?q=is%3Apr+author%3Aaissata983) |

## Summary

Status as read on GitHub on 5 December 2026.

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| A1: MCP tool `onset_date` (EF-08) | Validated, merged 30 November | Onset date of a commune and a year, computed by xclim; 10 of 10 H-T1 series; 1,215 real commune-years at 0.26 s (median) | `src/agritech/sowing/onset.py`, `docs/trials/ht1-onset.md`, #38 |
| Template trial | Done, with A1 | About 1 h from plan to documented tool, assisted by Claude Code; what the template lacks | `docs/trials/gabarit-essai.md`, #38 |
| A2: MCP tool `sowing_window` (EF-09) | In validation, CI green | Window of each commune (6 to 21 days) and the dry-spell risk of each date; 3 risks counted by hand; 0.038 s per call after start-up | `src/agritech/sowing/window.py`, #73 |
| AR: review of `weather_forecast` (K3) | Review posted 2 December | Tool solid; 3 points to fix (timeout, cache wording, README whitespace) | Review on #39 |
| AR: review of the EcoCrop parameters (KD3) | Review posted 2 December, changes pushed with Kadidiatou's agreement | 56 values checked on the FAO sheets; sorghum rainfall replaced; licence still open | Review and commit on #46 |
| Soil pH from one source | Draft, waits for #46 | `optimal_ph` leaves the zone profile; EcoCrop becomes the only source | #64 |

## 1. Onset date (A1)

Details: `src/agritech/sowing/README.md`, `docs/trials/ht1-onset.md`.

- **Tool:** `onset_date(commune, year)` returns the onset as an ISO date (`1999-05-23` for Kandi), or the answer "no onset this year", or an explicit error.
- **Engine:** xclim 1.0.1 `rain_season`, as the sprint plan asks. Two parameters needed a translation, checked on the ten H-T1 series: xclim rejects a dry run of `window_dry_start` days, so the 7 tolerated days become 8; xclim returns the day the threshold is reached, so 2 days are taken off to report the first day of the window (option A).
- **Real data:** on 1,215 commune-years (27 communes, 1981-2025), xclim and the sprint 1 hand-written rule agree on 1,212. The 3 differences (Kobli 1996, Pehunco 2008, Parakou 2024) come from the edge of xclim's check period and are explained in the trial note.
- **Test data in Git:** CHIRPS 1999 cropped around Kandi (226 KB), so that the validator can run the README example without the 45 yearly files.
- **Time:** median 0.26 s, p95 0.49 s; the first xclim call takes about 4 s, so the server warms up at start-up.

## 2. Sowing window (A2)

Details: `src/agritech/sowing/README.md`, section `sowing_window`.

| Step | Rule (all values in the zone profile) |
| --- | --- |
| Onsets | Each year of 1981-2010 (H-A calibration period), with two methods: Sivakumar (1988) and ANACIM |
| Start | The earlier of the two medians |
| End | The 75th percentile of the Sivakumar onsets: the day by which the season had started in 3 years out of 4 |
| Width | Never narrower than the gap between the two medians |
| Risk of a date | Share of years with a run of more than 7 dry days in the 30 days after it, with a 95 % interval |

- **Second method, ANACIM:** the variants written in the sprint 1 profile had no source. ANACIM's own definition was found in its 2022 GTP report (p. 2): 20 mm in the south of Senegal, 15 mm in the north, with up to 20 dry days. The southern threshold is used, zone A lying at that latitude.
- **NOAA CPC dropped:** over 1981-2010 it gives the same date as Sivakumar in 120 of 120 commune-years, so it would never widen the window.
- **Window end changed while coding:** the agreed rule "last date with a risk of 20 % or less" gave windows of four months, because the dry-spell risk stays at 0 to 7 % from June to early September. With the team, the end became the 75th percentile of the onsets.
- **Results:** windows of 6 to 21 days, from 4 May in the south to 13 June (Karimama); Parakou 5 to 13 May, 6.7 % risk on the first date (range 1.8 to 21.3 %).
- **Time:** the onsets of 30 years take about 2 s per method with xclim, so the server reads the rainfall CSV and computes the 27 communes once at start-up (129 s); a call then takes 0.038 s (median).

## 3. Reviews (task AR)

**`weather_forecast`, Kelyan (#39).** Checks rerun (156 tests), README example run (1.57 s, then 0.005 s from the cache). Points to fix: a 10 s timeout above the 3 s of ENF-01, a README sentence on the cache that the code does not follow (checked with a fake transport), and 55 empty lines holding a space. A first point, asking for a commune instead of coordinates, was wrong: the UML design specifies latitude and longitude.

**EcoCrop parameters, Kadidiatou (#46).**

- The 56 values were read again on the four FAO EcoCrop sheets: all identical.
- Sorghum rainfall: record 48747 caps it at 700 mm, below 1,214 of the 1,215 zone A commune-years. With Kadidiatou's agreement, the rainfall now comes from record 1982 (sweet sorghum, 300 to 3,000 mm), the only other *Sorghum bicolor* record, marked temporary.
- pH: EcoCrop becomes the only source; `optimal_ph` leaves the zone profile in #64.
- Licence: see section 5.

## 4. Decisions

- **xclim computes the onset** in every Sowing tool; `OnsetCriterion` stays the profile's model.
- **Second onset method: ANACIM at 20 mm**, cited from its report; NOAA CPC dropped.
- **Sowing window end: 75th percentile of the onsets**, not a risk threshold.
- **Reference years 1981-2010** for the window, as H-A requires; a profile value.
- **Soil pH from EcoCrop only**; crop requirements leave the zone profile.
- **Sorghum rainfall from EcoCrop record 1982**, until A4 checks it.
- **Places:** the weather tool keeps coordinates, as in the UML; tools on commune data keep a commune name.
- **EcoCrop licence:** the team continues with it while Messan decides.

## 5. Limits

- **EcoCrop and FAO licences not confirmed.** No licence is shown on EcoCrop; FAO's CC BY 4.0 covers its "corporate statistical databases", and EcoCrop is not in their list; the default FAO terms are non-commercial, outside the data policy of `AGENTS.md`. The same doubt applies to the FAO publications cited by the zone profile. Decision of Messan pending (ADR-0005).
- **ANACIM's threshold is regional**: at 15 mm, the gaps between methods would reach 14 days.
- **Thirty years give wide risk intervals**: one year in 30 is 3.3 %, with a range of 0.6 to 16.7 %.
- **The window ignores the crop**: the end of the useful season against `cycle_days` is left to the agent (EF-10).
- **Sowing server start-up of about two minutes** for the 27 communes.
- **"No onset"** is tested on built series only: every real year from 1981 to 2025 has an onset.
- **Exact publication day of the iSDAsoil maps** still not recorded (only 2021).

## 6. Carried over

- #73 (A2) and #64 (pH): validation by Kadidiatou; #64 after #46.
- SOW-001 and SOW-002: fill their figures in `tests/agents/reference/questions.jsonl` once the tools are on `main` (Parakou window: 05-05 to 05-13, 6.7 %).

## 7. Next (sprint 3)

1. Sowing agent in Fred, calling `onset_date`, `sowing_window` and `weather_forecast` (EF-10).
2. H-A: the window risks of 1981-2010 against the frequencies observed in 2011-2025, and against the fixed window.
3. A4: crop suitability from EcoCrop and iSDAsoil, with the sorghum rainfall checked.
4. iSDAsoil for an MCP tool: a professional account, or the open bulk maps read once.

## Cross-validation

| Reviewer | Verdict | Date |
| --- | --- | --- |
| | | |
