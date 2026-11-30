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
- `mcp_server.py`: the MCP tool `onset_date` (below).
- Sowing window and false-start risk: next tools.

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
