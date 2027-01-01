# sowing

## Purpose
When to sow: season onset, sowing window and false-start risk per commune.
What to sow: suitability score for maize, sorghum, cassava and cowpea.

## Owner
Team 1 (Sowing).

## Provides
Commune maps and season onset dates, to team 3.

## Status
- `onset.py`: season onset of a daily rainfall series, computed by xclim
  with the criterion of the zone profile. Domain code, no I/O.
- `zone_profile.py`: reads the zone profile (`config/zones/`).
- `window.py`: sowing window of a commune and dry-spell risk of each date.
  Domain code, no I/O.
- `suitability.py`: EcoCrop score of the four crops at a place, and its
  limiting factor. Domain code, reads only `config/crops/ecocrop.yaml`.
- `date_check.py`: a sowing date proposed by the user against the window
  and the end of the rains. Domain code, no I/O.
- `mcp_server.py`: the MCP tools `onset_date`, `sowing_window`,
  `sowing_date_check` and `crop_suitability` (below).
- `weather.py`, `weather_mcp_server.py`: the MCP tool `weather_forecast`
  (EF-14, below), owned by Kelyan (team 2).

## Tool `onset_date` (EF-08)

Rainy season onset date of a commune for a year since 1981, from CHIRPS
daily rainfall, with the onset criterion of the zone profile (Sivakumar 1988
by default). Base of the sowing window and of H-A.

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `commune` | text | `"Kandi"` | a commune of the zone profile; case is ignored |
| `year` | integer | `1999` | a year with a CHIRPS file (1981-2025 today) |

### Output

A `SourcedValue` (`agritech/core/tool_output.py`):

| Field | Onset found | No onset |
| --- | --- | --- |
| `value` | ISO date, `"1999-05-23"` | `"no onset this year"` |
| `unit` | `date` | `label` |
| `source` | CHIRPS v3 daily (rnl) and the criterion with its reference, CHIRPS URL | same |
| `as_of` | last day of the rainfall used (`1999-12-31`) | same |
| `uncertainty` | none: CHIRPS gives no daily uncertainty | none |

Explicit errors, never an invented value (ENF-03): commune outside the zone,
year without a CHIRPS file, commune without a polygon, rainfall stopping
before the onset can be decided.

### Example call

From the repository root, on the real CHIRPS sample kept in
`tests/sowing/data` (Kandi, 1999):

```bash
uv sync --group rainfall
uv run --group rainfall python scripts/call_onset_date.py --commune Kandi --year 1999
```

Result:

```json
{
  "value": "1999-05-23",
  "unit": "date",
  "source": {
    "name": "CHIRPS v3 daily, rnl product (Climate Hazards Center, UCSB); onset criterion sivakumar_1988 (Sivakumar M.V.K. (1988), Agricultural and Forest Meteorology 42(4), 295-305)",
    "url": "https://www.chc.ucsb.edu/data/chirps3"
  },
  "as_of": "1999-12-31",
  "uncertainty": null
}
```

Checked by hand: from 1 May, the first 3-day window reaching 20 mm is
23-25 May (1.5 + 14.3 + 18.2 = 34.0 mm), and the longest run under 1 mm in
the following 30 days is 4 days. Add `--chirps-dir` and `--boundaries-dir`
to use the full data (`docs/data/chirps.md`). Loading xclim prints `pint`
"Redefining" warnings: they are harmless.

### Serve it

```bash
uv run --group rainfall uvicorn agritech.sowing.mcp_server:create_app --factory --port 8001
```

Environment (`.env.example`): `AGRITECH_CHIRPS_DIR`, `AGRITECH_BOUNDARIES_DIR`,
and optionally `AGRITECH_ZONE_PROFILE` (default `config/zones/zone-a.yaml`).
File names come from the profile (`sources.rainfall.file_pattern`,
`sources.boundaries.file`), not from the code (EF-01). The profile is read on
every call: a changed criterion applies without a restart (CA-02).

### Criterion translated to xclim

`xclim.indicators.atmos.rain_season` (xclim 1.0.1) computes the onset. The
profile keeps its own words; `onset.xclim_parameters` translates them:

| Profile | xclim | Note |
| --- | --- | --- |
| `window_days`, `window_threshold_mm` | `window_wet_start`, `thresh_wet_start` | "at least": 20.0 mm passes |
| `max_dry_spell_days` (7 tolerated) | `window_dry_start` = 8 | xclim rejects a dry run of `window_dry_start` days |
| `check_days`, `wet_day_mm` | `window_not_dry_start`, `thresh_dry_start` | |
| `search_from`, `search_to` | `date_min_start`, `date_max_start` | apply to the first day of the window |
| `onset_day: first_day_of_window` | xclim date minus (`window_days` - 1) | xclim returns the day the threshold is reached |

### Response time (ENF-01, limit 3 s)

Measured on 2026-11-28, Windows laptop, CPU only, after the start-up warm-up:

| Data | Calls | Median | p95 | Max |
| --- | ---: | ---: | ---: | ---: |
| Full CHIRPS grid, 27 communes x 45 years | 1,215 | 0.26 s | 0.49 s | 0.99 s |
| Sample of `tests/sowing/data`, Kandi 1999 | 1 | 0.18 s | | |

The first xclim computation compiles numba code and takes about 4 s: the
server runs it once at start-up (`_warm_up`, about 5 s), so that no user
waits for it.

### Limits

- **Check period, as xclim defines it:** no dry run of 8 days may start in
  the 33 days from the day the threshold is reached; a day of 1 mm or less
  is dry. Over 1,215 real commune-years, 3 dates differ from the earlier
  hand-written rule (dry run contained in the 30 days from the first day of
  the window): Kobli 1996, Pehunco 2008, Parakou 2024
  (`docs/trials/ht1-onset.md`). The ten H-T1 series give the same dates.
- Every year from 1981 to 2025 has an onset in all 27 communes: the "no
  onset" answer is tested on built series only.
- No uncertainty: CHIRPS is a satellite-gauge estimate averaged over the
  commune; a farmer's field may differ.
- One CHIRPS file per year, one commune per call. The current year is
  answered only once its rainfall covers the check period.
- xclim brings about 30 packages (`DEPENDANCES.md`, group `rainfall`).

### Deviations from the template

None from an ADR. Same as the diagnosis server: data locations come from
environment variables, and the server warms up at start-up.

## Tool `sowing_window` (EF-09)

For a commune, the advised sowing window and, for each date of it, the
historical risk of a dry spell of more than 7 days in the 30 days after
sowing. Main answer of the Sowing agent (EF-10), reference question SOW-002,
base of H-A.

### Rules

All values come from the `sowing_window` section of the zone profile.

| Step | Rule | Profile value |
| --- | --- | --- |
| Onsets | Each reference year, with two methods: the profile criterion (Sivakumar 1988) and ANACIM | `reference_years` 1981-2010; `second_onset_method` |
| Start | The earlier of the two medians | |
| End | The 75th percentile of the Sivakumar onsets: the day by which the season had started in 3 years out of 4 | `end_percentile` 75 |
| Width | Never narrower than the gap between the two medians | |
| Risk of a date | Share of reference years with a run of more than 7 dry days (under 1 mm; missing counts as dry) in the 30 days from that date | `risk_days` 30, `max_dry_spell_days` 7 |
| Enough data | At least 20 reference years with an onset, for each method | `min_years` 20 |

Medians and percentiles are by nearest rank: an observed day, never an
average of two days. 1981-2010 is the calibration period of H-A (J1
minutes); H-A checks these risks against 2011-2025.

**Second method, ANACIM** (Senegal's meteorological agency), *Rapport annuel
du GTP national 2022*, p. 2 (https://www.anacim.sn/IMG/pdf/rapport_annuel_gtp_2022.pdf):
"pluviométrie cumulée sur 1 ou 3 jours consécutifs [...] supérieure à 20 mm
au Sud et 15 mm au Nord et non suivie d'un arrêt de plus de 20 jours dans les
trente (30) jours qui suivent". In the profile: the Sivakumar criterion with
`max_dry_spell_days` 20, at 20 mm, the threshold of southern Senegal, at the
latitude of zone A. ANACIM gives no earliest date: 1 May is kept.

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `commune` | text | `"Parakou"` | a commune of the zone profile; case is ignored |

### Output

`structured_content.values`: a list of `WindowValue`, the common
`SourcedValue` plus `role` and `day`:

| `role` | `value` | `unit` | `uncertainty` |
| --- | --- | --- | --- |
| `start` | calendar day, `"05-05"` | `month-day` | none |
| `end` | calendar day, `"05-13"` | `month-day` | none |
| `risk`, one per date of the window | percent, `6.7` | `%` | 95 % Wilson interval, in percent |

`source` names CHIRPS v3, the reference years, both criteria and the risk
rule; `as_of` is the last day of the reference years (`2010-12-31`). The
text read by the model says that the risk is historical, not a forecast.
Explicit errors (ENF-03): commune outside the zone, no daily rainfall over
the reference years, fewer than 20 years with an onset.

### Example call

From the repository root, on the real Parakou sample kept in
`tests/sowing/data` (1981-2010):

```bash
uv sync --group rainfall
uv run --group rainfall python scripts/call_sowing_window.py --commune Parakou
```

Result:

```text
first call (onsets computed): 3.71 s
second call: 0.05 s
Sowing window for Parakou: 05-05 to 05-13 (calendar days).
Historical risk of a dry spell after sowing, per date (share of past years, with its 95 % range; not a forecast):
05-05: 6.7 % (1.8 to 21.3 %)
[... one line per date, 6.7 % for each date up to 05-13 ...]
05-13: 6.7 % (1.8 to 21.3 %)
Source: CHIRPS v3 daily, rnl product (Climate Hazards Center, UCSB), 1981-2010; onset criteria sivakumar_1988 and anacim (ANACIM (Senegal), Rapport annuel du GTP national 2022, p. 2); risk: dry run of more than 7 days in the 30 days after sowing (https://www.chc.ucsb.edu/data/chirps3).
```

Pass `--rainfall-csv` with the CSV of `scripts/chirps_by_commune.py` for the
27 communes. The risks of three dates are counted by hand on built years in
`tests/sowing/test_window.py`.

### Serve it

Same server as `onset_date`, with `AGRITECH_RAINFALL_CSV` set
(`.env.example`). At start-up the server loads the CSV and computes the
onsets of every commune of the profile, so that no user waits for xclim.
The onsets are kept per commune and per profile values: a changed profile
is computed again on the next call (CA-02).

### Response time (ENF-01, limit 3 s)

Measured on 2026-12-05, Windows laptop, CPU only, full CSV of the 27
communes:

| Step | Time |
| --- | --- |
| Start-up: xclim warm-up and onsets of the 27 communes | 129 s, once |
| Call, after start-up, 27 communes | median 0.038 s, max 0.063 s |
| Call of a commune not computed yet (sample, or changed profile) | about 3.7 s |

xclim works year by year (about 65 ms a year and a method), hence the
computation at start-up.

### Windows of zone A

Computed on 2026-12-05 (CHIRPS v3, 1981-2010):

| Commune | Window | Days | Risk of the first date |
| --- | --- | ---: | ---: |
| Banikoara | 05-14 to 05-22 | 9 | 0.0 % |
| Gogounou | 05-07 to 05-15 | 9 | 3.3 % |
| Kandi | 05-14 to 05-21 | 8 | 0.0 % |
| Karimama | 05-24 to 06-13 | 21 | 13.3 % |
| Malanville | 05-13 to 05-29 | 17 | 13.3 % |
| Segbana | 05-10 to 05-21 | 12 | 10.0 % |
| Boukombe | 05-09 to 05-29 | 21 | 6.7 % |
| Kerou | 05-10 to 05-22 | 13 | 3.3 % |
| Kobli | 05-10 to 05-22 | 13 | 0.0 % |
| Kouande | 05-10 to 05-23 | 14 | 0.0 % |
| Materi | 05-13 to 05-25 | 13 | 3.3 % |
| Natitingou | 05-07 to 05-18 | 12 | 3.3 % |
| Pehunco | 05-08 to 05-14 | 7 | 3.3 % |
| Tanguieta | 05-10 to 05-23 | 14 | 3.3 % |
| Toucountouna | 05-05 to 05-16 | 12 | 6.7 % |
| Bembereke | 05-06 to 05-20 | 15 | 3.3 % |
| Kalale | 05-04 to 05-12 | 9 | 6.7 % |
| N'dali | 05-05 to 05-10 | 6 | 3.3 % |
| Nikki | 05-04 to 05-17 | 14 | 3.3 % |
| Parakou | 05-05 to 05-13 | 9 | 6.7 % |
| Perere | 05-07 to 05-13 | 7 | 3.3 % |
| Sinende | 05-07 to 05-19 | 13 | 3.3 % |
| Tchaourou | 05-04 to 05-11 | 8 | 3.3 % |
| Bassila | 05-04 to 05-12 | 9 | 3.3 % |
| Copargo | 05-04 to 05-13 | 10 | 3.3 % |
| Djougou | 05-04 to 05-12 | 9 | 3.3 % |
| Ouake | 05-08 to 05-13 | 6 | 3.3 % |

### Limits

- **The risk changes little inside a window:** the dry-spell risk falls
  as the season settles and stays low from June to early September, so it
  cannot end the window by itself (a 20 % threshold, first planned, gave
  windows of four months). The end comes from the onsets.
- **Thirty years give wide intervals:** one year in 30 is 3.3 %, with a 95 %
  range of 0.6 to 16.7 %. The interval is in the output.
- **ANACIM's threshold is regional** (20 mm south, 15 mm north of Senegal):
  the southern one is used; at 15 mm the gaps, so the minimum widths, would
  reach 14 days (Karimama).
- **No crop:** the window is the same for the four crops; the end of the
  useful season against `cycle_days` (EF-10) is left to the agent.
- **Start-up of about two minutes** for the 27 communes.

### Deviations from the template

- **Two more fields** (`role`, `day`), as `ForecastValue` does for the
  weather: a start, an end and risks would otherwise be told apart only by
  their unit.
- **A list** in `structured_content`, as the sprint 2 plan allows.
- No deviation from an ADR.

## Tool `sowing_date_check` (EF-10)

A sowing date proposed by the user, judged on the same past rainfall as the
window (1981-2010): is it a false start, and does the crop cycle end before
the rains do? The Sowing agent needs it to evaluate a date and to relate
the end of the useful season to the crop cycle without computing a figure
itself.

### Rules (zone profile)

| Finding | Rule | Profile |
| --- | --- | --- |
| False-start risk | as `sowing_window`: share of years with a dry run of more than 7 days in the 30 days from the date, 95 % Wilson range | `sowing_window` |
| Position | before, in or after the window of the commune | `sowing_window` |
| Crop cycle | `cycle_days` of the crop, and its end: the date plus the cycle | `crops` |
| End of the rains | Sivakumar (1988), p. 298: "the date after 1 September following which no rain occurs over a period of 20 days"; "no rain" read as a day below 1 mm, the dry day of the onset criterion; median over the years (nearest rank) | `season_end` |
| Margin | median end of the rains minus the end of the cycle, in days; negative when the cycle ends after the rains | |
| Cycle within the season | share of years in which the cycle ended on or before that year's end of the rains, 95 % Wilson range | |

The end of the rains is computed by a plain loop, not by xclim: the rule
is one test per day, checked by hand in `tests/sowing/test_date_check.py`
(six built years, and one proposed date on three built years).

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `commune` | text | `"Parakou"` | a commune of the zone profile; case is ignored |
| `day` | text | `"05-20"` | `MM-DD`, or `YYYY-MM-DD` with the year ignored |
| `crop` | text | `"maize"` | a crop of the zone profile: maize, sorghum, cowpea, cassava |

### Output

A list of `DateCheckValue` (a `SourcedValue` with `kind`), in
`structured_content.values`:

| `kind` | Example (Parakou, maize, 05-05) | `unit` |
| --- | --- | --- |
| `risk` | `6.7` (range 1.8 to 21.3) | `%` |
| `position` | `in the window (05-05 to 05-13)` | `label` |
| `cycle_days` | `120` | `days` |
| `cycle_end` | `09-02` (`03-06 of the next year` for cassava) | `month-day` |
| `season_end` | `10-31` | `month-day` |
| `margin_days` | `59` | `days` |
| `cycle_within_season` | `100.0` (range 88.6 to 100.0) | `%` |

The text says "historical, not a forecast". Errors (`is_error`): a commune
or a crop outside the profile, a day that is not a date, a commune without
the daily rainfall of the reference years.

### Example

On the real Parakou sample (`AGRITECH_RAINFALL_CSV` set to
`tests/sowing/data/rainfall_parakou_1981_2010.csv`), checked on 2026-12-20:

| Proposed | Risk | Position | Cycle ends | End of rains | Margin | Cycle within season |
| --- | ---: | --- | --- | --- | ---: | ---: |
| maize, 05-05 | 6.7 % | in the window | 09-02 | 10-31 | 59 | 100.0 % |
| maize, 06-20 | 10.0 % | after | 10-18 | 10-31 | 13 | 93.3 % |
| cowpea, 04-20 | 13.3 % | before | 07-19 | 10-31 | 104 | 100.0 % |
| sorghum, 07-15 | 0.0 % | after | 11-22 | 10-31 | -22 | 3.3 % |
| cassava, 05-10 | 6.7 % | in the window | 03-06 of the next year | 10-31 | -126 | 0.0 % |

### Response time (ENF-01, limit 3 s)

0.04 to 0.05 s once the commune's window is computed, which the server
does at start-up for every commune; the first call of a commune not
computed yet takes the window's computation (about 4 s, 9 s on the first
xclim call of a cold process).

### Limits

- **One end of the rains for every crop:** the rule says when the rains
  stop, not when the soil runs dry; a crop finishing on stored water after
  the rains is not seen.
- **Cassava** stays in the field through the dry season by design: a
  negative margin is expected and does not mean failure.
- **Cycle from the zone profile** (FAO sheets), not from the variety the
  farmer sows; varieties of northern Benin may be shorter.
- **Thirty years:** one year is 3.3 %, as for the window.

### Deviations from the template

- **One more field** (`kind`), as `WindowValue`: the findings would
  otherwise be told apart only by their unit.
- **A list** in `structured_content`, as `sowing_window`.
- No deviation from an ADR.

## Tool `crop_suitability` (EF-12)

What to sow: how well maize, sorghum, cassava and cowpea suit a place, from
the soil and the climate, with the FAO EcoCrop model. The agent ranks the
crops from it (EF-13, sprint 4).

### Rule

For each crop and each factor, the value of the place is placed on the
crop's EcoCrop ranges (`config/crops/ecocrop.yaml`, task KD3):

| Value of the place | Factor score |
| --- | --- |
| inside the optimal range | 1 |
| outside the absolute range | 0 |
| between them | linear: `(value - absolute_min) / (optimal_min - absolute_min)` below the optimum, `(absolute_max - value) / (absolute_max - optimal_max)` above |

**Crop score = the lowest of the three factor scores** (law of the minimum,
EcoCrop model, Ramirez-Villegas et al., 2013, *Agricultural and Forest
Meteorology* 170, 67-78). The factors at that score are the **limiting
factors**; there is none when the score is 1. **Range:** the score again with
the soil pH one standard deviation lower and higher (iSDAsoil gives it); the
range is the lowest and highest score over that interval.

| Factor | Value at the place | Source (zone profile, `crop_suitability`) |
| --- | --- | --- |
| `soil_ph` | pH 0-20 cm, mean and standard deviation | iSDAsoil open maps, 30 m (`docs/data/isdasoil.md`) |
| `rainfall_mm` | mean annual total 1981-2010 | CHIRPS v3, 0.05 degree (`docs/data/chirps.md`) |
| `temperature_c` | mean 2 m temperature, May to October 1981-2010 | ERA5-Land, 0.1 degree (`docs/data/era5-land.md`) |

The 10 cases computed by hand are in `tests/sowing/data/suitability_cases.csv`
(CA-04, computation part), with the working of each one.

### Inputs

| Name | Type | Example | Rule |
| --- | --- | --- | --- |
| `commune` | text | `"Parakou"` | a commune of the zone profile: the centre of its polygon is used |
| `latitude`, `longitude` | decimal degrees | `9.35`, `2.6167` | a point, instead of a commune |

### Output

A list of `SuitabilityValue` (a `SourcedValue` with `kind`, `crop` and
`limiting`), in `structured_content.values`: first the three conditions of
the place, then one score per crop.

| `kind` | `value` | `unit` | Uncertainty |
| --- | --- | --- | --- |
| `soil_ph` | `6.1` | `pH` | mean plus and minus one standard deviation |
| `rainfall_mm` | `1222` | `mm/year` | none |
| `temperature_c` | `25.2` | `degrees C` | none |
| `score`, one per crop | `0.9` | `score 0-1` | range with the soil pH uncertainty |

Each score cites its EcoCrop record (sorghum: rainfall from record 1982) and
the model; its `as_of` is the date of the newest map (iSDAsoil, 2021-04-22).
The text says that a score is not a yield. Errors (`is_error`): a commune
outside the zone, a commune and a point given together, a point outside the
maps or without a prediction (water, rock, town).

### Data, prepared once

Three maps, prepared on 2026-12-17, outside Git, in `AGRITECH_SUITABILITY_DIR` (team Drive), with the
file names of the zone profile:

```bash
uv sync --group rainfall
uv run python scripts/isdasoil_ph_crop.py --boundaries <geoBoundaries-BEN-ADM2.geojson> \
    --out <dir>/isdasoil_ph_0_20_zone_a.tif           # about 2.5 min, 87 MB
uv run python scripts/rainfall_normal.py --tif-dir <CHIRPS GeoTIFFs> \
    --out <dir>/chirps_v3_annual_mean_1981_2010.tif   # about 12 s
uv run python scripts/era5_land_temperature.py --input <era5_land.nc> \
    --out <dir>/era5_land_t2m_may_oct_1981_2010.tif   # after the CDS download
```

### Example call

From the repository root, on the real samples kept in `tests/sowing/data`
(the three maps cut around Kandi, and the Kandi polygon):

```bash
uv sync --group rainfall
uv run --group rainfall python scripts/call_crop_suitability.py --commune Kandi
```

Result, checked on 2026-12-17 (sources shortened here, given in full by the
tool):

```text
Conditions at Kandi (centre of the commune: 11.2104, 2.9665):
- soil_ph: 6.0 pH (one standard deviation: 5.9 to 6.1); source: iSDAsoil ...
- rainfall_mm: 1033.0 mm/year; source: CHIRPS v3 daily ..., mean annual total 1981-2010 ...
- temperature_c: 27.3 degrees C; source: ERA5-Land monthly means, 2 m temperature, May-October 1981-2010 ...
Crop suitability, from 0 (outside the crop's tolerance) to 1 (optimal); not a yield:
- maize: 1.0 (range 1.0 to 1.0 with the soil pH uncertainty), limiting factor: none; source: FAO EcoCrop, Zea mays, record 2175 ...
- sorghum: 0.98 (range 0.98 to 0.98 ...), limiting factor: rainfall_mm; source: FAO EcoCrop, Sorghum bicolor, record 48747 (rainfall: record 1982) ...
- cassava: 1.0 (...), limiting factor: none ...
- cowpea: 1.0 (...), limiting factor: none ...
```

With the maps of the whole zone: `--maps-dir <AGRITECH_SUITABILITY_DIR>
--boundaries-dir <AGRITECH_BOUNDARIES_DIR>`.

### Suitability of zone A

Computed on 2026-12-17 at the centre of each commune (limiting factor in
brackets):

| Commune | pH | Rainfall (mm) | Temp. (degrees C) | Maize | Sorghum | Cassava | Cowpea |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| Banikoara | 6.0 | 1018 | 27.3 | 1.00 | 0.99 (rain) | 1.00 | 1.00 |
| Gogounou | 6.1 | 1047 | 26.6 | 1.00 | 0.98 (rain) | 1.00 | 1.00 |
| Kandi | 6.0 | 1033 | 27.3 | 1.00 | 0.98 (rain) | 1.00 | 1.00 |
| Karimama | 6.4 | 818 | 28.6 | 1.00 | 1.00 | 0.64 (rain) | 1.00 |
| Malanville | 6.0 | 1122 | 28.6 | 1.00 | 0.94 (rain) | 1.00 | 1.00 |
| Segbana | 5.9 | 1049 | 26.9 | 1.00 | 0.98 (rain) | 1.00 | 1.00 |
| Boukombe | 6.0 | 1070 | 25.8 | 1.00 | 0.96 (rain) | 1.00 | 1.00 |
| Kerou | 5.9 | 1091 | 26.4 | 1.00 | 0.95 (rain) | 1.00 | 1.00 |
| Kobli | 5.9 | 1086 | 26.9 | 1.00 | 0.96 (rain) | 1.00 | 1.00 |
| Kouande | 6.0 | 1193 | 25.1 | 1.00 | 0.90 (rain) | 1.00 | 1.00 |
| Materi | 6.0 | 1003 | 27.4 | 1.00 | 1.00 (rain) | 1.00 | 1.00 |
| Natitingou | 5.8 | 1208 | 24.9 | 0.99 (rain) | 0.90 (rain) | 1.00 | 1.00 |
| Pehunco | 6.0 | 1171 | 25.6 | 1.00 | 0.91 (rain) | 1.00 | 1.00 |
| Tanguieta | 6.1 | 1004 | 27.4 | 1.00 | 1.00 (rain) | 1.00 | 1.00 |
| Toucountouna | 5.9 | 1197 | 25.0 | 1.00 | 0.90 (rain) | 1.00 | 1.00 |
| Bembereke | 5.9 | 1133 | 26.0 | 1.00 | 0.93 (rain) | 1.00 | 1.00 |
| Kalale | 6.0 | 1177 | 26.2 | 1.00 | 0.91 (rain) | 1.00 | 1.00 |
| N'dali | 6.1 | 1213 | 25.5 | 0.98 (rain) | 0.89 (rain) | 1.00 | 1.00 |
| Nikki | 5.9 | 1081 | 25.4 | 1.00 | 0.96 (rain) | 1.00 | 1.00 |
| Parakou | 6.1 | 1222 | 25.2 | 0.96 (rain) | 0.89 (rain) | 1.00 | 1.00 |
| Perere | 6.0 | 1184 | 25.2 | 1.00 | 0.91 (rain) | 1.00 | 1.00 |
| Sinende | 5.9 | 1154 | 25.6 | 1.00 | 0.92 (rain) | 1.00 | 1.00 |
| Tchaourou | 5.8 | 1219 | 25.2 | 0.97 (rain) | 0.89 (rain) | 1.00 | 1.00 |
| Bassila | 5.9 | 1255 | 25.2 | 0.91 (rain) | 0.87 (rain) | 1.00 | 1.00 |
| Copargo | 5.9 | 1283 | 24.7 | 0.86 (rain) | 0.86 (rain) | 1.00 | 1.00 |
| Djougou | 5.9 | 1230 | 25.2 | 0.95 (rain) | 0.88 (rain) | 1.00 | 1.00 |
| Ouake | 6.0 | 1349 | 24.8 | 0.75 (rain) | 0.83 (rain) | 1.00 | 1.00 |

Sorghum at Materi and Tanguieta: 0.998, shown 1.00, still limited by
rainfall (1,003 and 1,004 mm, just above its optimum of 1,000 mm).

### Response time (ENF-01, limit 3 s)

Measured on 2026-12-17, three maps read at each call: on the zone maps,
Parakou 0.116 s (first call) and 0.033 s (second); on the Kandi samples,
0.116 s and 0.058 s; over 20 calls on 5 communes, median 0.034 s, max
0.126 s.

### Limits

- **Little difference between crops in zone A:** soil pH (5.8 to 6.4) and
  growing-season temperature (24.7 to 28.6 degrees C) are in the optimal
  range of the four crops at every commune centre; only rainfall lowers a
  score (maize and sorghum in the wet south, cassava at Karimama). Ranking
  crops (EF-13) will need more than these three factors: the season, the
  weather and the prices, as EF-13 states.
- **A map not prepared** (for example after a change of months in the
  profile) gives an explicit error naming the missing file.
- **Three factors only:** EcoCrop also has soil depth, texture, fertility
  and salinity, not in `config/crops/ecocrop.yaml`; a crop can score 1 on a
  shallow or stony soil.
- **Annual rainfall, not its timing:** a good total with a long dry spell
  scores well; the sowing window covers the timing.
- **One season (May to October) for every crop:** cassava stays in the field
  longer.
- **Sorghum rainfall from sweet sorghum** (record 1982): it scores 0.83 to 1
  over zone A (check in `docs/data/ecocrop-parameters.md`, limit 1).
- **Predictions, not measurements:** iSDAsoil is a model at 30 m, ERA5-Land a
  reanalysis at 9 km; the pH range shows only the soil part of the
  uncertainty.
- **A score is not a yield:** it says how far the place is from what the
  crop needs, not how much it will produce.

### Deviations from the template

- **Three more fields** (`kind`, `crop`, `limiting`), as `WindowValue` and
  `ForecastValue` do: conditions and scores would otherwise be told apart
  only by their unit.
- **A list** in `structured_content`, as `sowing_window`.
- No deviation from an ADR.

## Tool `weather_forecast` (EF-14)

Owner: Kelyan (team 2), reviewed by Aissata. Daily rain and temperature
forecast for a commune of the zone or a point, for the Sowing agent to adjust
its advice to the coming days (EF-13).

### Files

| File | Role |
| --- | --- |
| `weather.py` | `parse_forecast` and `centroid` (pure), `OpenMeteoClient` (HTTP call and cache) |
| `weather_mcp_server.py` | The MCP tool, case A of the template, and the commune lookup |
| `tests/sowing/test_weather.py` | 27 tests, no network: a recorded response, fake transports and a fake commune polygon |
| `tests/sowing/data/open_meteo_parakou.json` | Open-Meteo response recorded at Parakou on 28 November 2026, 14 days |
| `scripts/record_open_meteo.py` | Records that response again |
| `scripts/call_weather.py` | Calls the tool twice through MCP and times it |

### Inputs

Either a commune, or a point. Not both.

| Parameter | Type | Meaning |
| --- | --- | --- |
| `commune` | text | A commune of the zone profile, for example `Kandi` (case ignored) |
| `latitude` | number | -90 to 90, with `longitude` |
| `longitude` | number | -180 to 180, with `latitude` |
| `days` | integer | 1 to 14, default 14 |

### Where the coordinates come from

For a commune, the tool reads the zone profile and the commune polygons of
geoBoundaries (`sources.boundaries.file` of the profile, in the folder
`AGRITECH_BOUNDARIES_DIR`), the same file as `onset_date`. It asks the
forecast at the centre of the polygon (centroid of its outer ring, of its
largest part for a commune made of several parts). The first line of the
text gives that point, for example
`Forecast for Kandi (centre of the commune: 11.15, 2.95)`. A commune
outside the profile, or without a polygon, is an explicit error.

Given as a point, the coordinates come from the caller: the agent, or a
user who shares a location.

### Output

`structured_content.values`: one `ForecastValue` per day and variable, in
this order: all days of `precipitation_sum` (mm), then `temperature_2m_max`
(°C), then `temperature_2m_min` (°C). `as_of` is the forecast day, in local
time at the point. `source` is `Open-Meteo, CC BY 4.0`
(https://open-meteo.com/). The text read by the model gives one line per day
and the attribution "Weather data by Open-Meteo.com".

A bad request, an unreachable API or a missing value returns an explicit
error (`is_error`), never an invented value (ENF-03).

### Example

```bash
uv run python scripts/call_weather.py --latitude 9.34 --longitude 2.63 --days 3
```

With a commune, once `AGRITECH_BOUNDARIES_DIR` is set as for `onset_date`:

```bash
uv run python scripts/call_weather.py --commune Kandi --days 3
```

Result on 28 November 2026, from Kelyan's laptop (the line "Forecast for
the point" was added on 4 December). The script asks
Open-Meteo live, so the values change every day; the times and the line
"Open-Meteo asked 1 time(s)" should stay close:

```text
first call: 0.432 s
second call: 0.007 s
Forecast for 9.34, 2.63
2026-11-28: rain 0.0 mm, min 22.5 °C, max 35.1 °C
2026-11-29: rain 0.0 mm, min 21.8 °C, max 34.9 °C
2026-11-30: rain 0.0 mm, min 19.1 °C, max 34.1 °C
Source: Open-Meteo, CC BY 4.0 (https://open-meteo.com/). Weather data by Open-Meteo.com.
Open-Meteo asked 1 time(s)
```

As an MCP server, for Fred:

```bash
uv run uvicorn agritech.sowing.weather_mcp_server:create_app --factory --port 8079
```

### Cache

Each answer is kept **3 hours** in memory (`CACHE_SECONDS`): Open-Meteo
updates its models every few hours, and the free API allows fewer than
10,000 calls a day (`docs/legal/terms-of-use.md`). The cache key rounds
latitude and longitude to 0.01 degree, which makes fixed cells of about
1 km: two points in the same cell share an entry, but two close points on
either side of a cell boundary make two calls. The cache is lost when the
server restarts.

### Response time

Measured on 28 November 2026 on Kelyan's laptop (Intel Core i5-8365U,
16 GB, home connection), with `scripts/call_weather.py`:

| Call | Time |
| --- | --- |
| First call through MCP, Open-Meteo asked over the network | 0.432 s |
| Second call through MCP, from the cache | 0.007 s |
| Open-Meteo alone, 14 days (`scripts/record_open_meteo.py`) | 1.16 s |

Under the 3-second limit of ENF-01. The network time depends on the
connection; the cache removes it for 3 hours. Open-Meteo is given at most
2.5 s (`TIMEOUT_SECONDS`): past that, the tool returns an explicit error
rather than a late answer.

### Deviations from the template

- **One more field**: each value is a `ForecastValue`, the common
  `SourcedValue` plus `variable`, because rain and the two temperatures would
  otherwise be told apart only by their unit.
- **A list**: the tool returns a list of values in `structured_content`,
  not a single `SourcedValue`, as the sprint 2 plan allows.
- **Own server file**: `weather_mcp_server.py` rather than a shared
  `mcp_server.py`, so that it does not collide with the Sowing tools of
  team 1.

### Limits

- Forecast, not observation: the further the day, the less reliable. No
  uncertainty is given, because Open-Meteo's free daily forecast gives none.
- No place is written in the code (EF-01): communes and the polygon file
  come from the zone profile, and days are counted in the point's own time
  zone (`timezone=auto`).
- The centre of a commune stands for the whole commune: a large commune may
  get rain on one side and not the other.
- Free API for non-commercial use only; a deployment beyond the project
  needs a paid plan (`docs/legal/terms-of-use.md`).
