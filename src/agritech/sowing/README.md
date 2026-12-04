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
- `weather.py`, `weather_mcp_server.py`: the MCP tool `weather_forecast`
  (EF-14, below), owned by Kelyan (team 2).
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
 
## Tool `weather_forecast` (EF-14)
 
Owner: Kelyan (team 2), reviewed by Aissata. Daily rain and temperature
forecast at a point, for the Sowing agent to adjust its advice to the coming
days (EF-13).sowing
Purpose
When to sow: season onset, sowing window and false-start risk per commune.
What to sow: suitability score for maize, sorghum, cassava and cowpea.
Owner
Team 1 (Sowing).
Provides
Commune maps and season onset dates, to team 3.
Status
`onset.py`: season onset of a daily rainfall series, computed by xclim
with the criterion of the zone profile. Domain code, no I/O.
`zone_profile.py`: reads the zone profile (`config/zones/`).
`mcp_server.py`: the MCP tool `onset_date` (below).
`weather.py`, `weather_mcp_server.py`: the MCP tool `weather_forecast`
(EF-14, below), owned by Kelyan (team 2).
Sowing window and false-start risk: next tools.
Tool `onset_date` (EF-08)
Rainy season onset date of a commune for a year since 1981, from CHIRPS
daily rainfall, with the onset criterion of the zone profile (Sivakumar 1988
by default). Base of the sowing window and of H-A.
Inputs
Name	Type	Example	Rule
`commune`	text	`"Kandi"`	a commune of the zone profile; case is ignored
`year`	integer	`1999`	a year with a CHIRPS file (1981-2025 today)
Output
A `SourcedValue` (`agritech/core/tool_output.py`):
Field	Onset found	No onset
`value`	ISO date, `"1999-05-23"`	`"no onset this year"`
`unit`	`date`	`label`
`source`	CHIRPS v3 daily (rnl) and the criterion with its reference, CHIRPS URL	same
`as_of`	last day of the rainfall used (`1999-12-31`)	same
`uncertainty`	none: CHIRPS gives no daily uncertainty	none
Explicit errors, never an invented value (ENF-03): commune outside the zone,
year without a CHIRPS file, commune without a polygon, rainfall stopping
before the onset can be decided.
Example call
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
Serve it
```bash
uv run --group rainfall uvicorn agritech.sowing.mcp_server:create_app --factory --port 8001
```
Environment (`.env.example`): `AGRITECH_CHIRPS_DIR`, `AGRITECH_BOUNDARIES_DIR`,
and optionally `AGRITECH_ZONE_PROFILE` (default `config/zones/zone-a.yaml`).
File names come from the profile (`sources.rainfall.file_pattern`,
`sources.boundaries.file`), not from the code (EF-01). The profile is read on
every call: a changed criterion applies without a restart (CA-02).
Criterion translated to xclim
`xclim.indicators.atmos.rain_season` (xclim 1.0.1) computes the onset. The
profile keeps its own words; `onset.xclim_parameters` translates them:
Profile	xclim	Note
`window_days`, `window_threshold_mm`	`window_wet_start`, `thresh_wet_start`	"at least": 20.0 mm passes
`max_dry_spell_days` (7 tolerated)	`window_dry_start` = 8	xclim rejects a dry run of `window_dry_start` days
`check_days`, `wet_day_mm`	`window_not_dry_start`, `thresh_dry_start`	
`search_from`, `search_to`	`date_min_start`, `date_max_start`	apply to the first day of the window
`onset_day: first_day_of_window`	xclim date minus (`window_days` - 1)	xclim returns the day the threshold is reached
Response time (ENF-01, limit 3 s)
Measured on 2026-11-28, Windows laptop, CPU only, after the start-up warm-up:
Data	Calls	Median	p95	Max
Full CHIRPS grid, 27 communes x 45 years	1,215	0.26 s	0.49 s	0.99 s
Sample of `tests/sowing/data`, Kandi 1999	1	0.18 s		
The first xclim computation compiles numba code and takes about 4 s: the
server runs it once at start-up (`_warm_up`, about 5 s), so that no user
waits for it.
Limits
Check period, as xclim defines it: no dry run of 8 days may start in
the 33 days from the day the threshold is reached; a day of 1 mm or less
is dry. Over 1,215 real commune-years, 3 dates differ from the earlier
hand-written rule (dry run contained in the 30 days from the first day of
the window): Kobli 1996, Pehunco 2008, Parakou 2024
(`docs/trials/ht1-onset.md`). The ten H-T1 series give the same dates.
Every year from 1981 to 2025 has an onset in all 27 communes: the "no
onset" answer is tested on built series only.
No uncertainty: CHIRPS is a satellite-gauge estimate averaged over the
commune; a farmer's field may differ.
One CHIRPS file per year, one commune per call. The current year is
answered only once its rainfall covers the check period.
xclim brings about 30 packages (`DEPENDANCES.md`, group `rainfall`).
Deviations from the template
None from an ADR. Same as the diagnosis server: data locations come from
environment variables, and the server warms up at start-up.
Tool `weather_forecast` (EF-14)
Owner: Kelyan (team 2), reviewed by Aissata. Daily rain and temperature
forecast at a point, for the Sowing agent to adjust its advice to the coming
days (EF-13).
Files
File	Role
`weather.py`	`parse_forecast` (pure) and `OpenMeteoClient` (HTTP call and cache)
`weather_mcp_server.py`	The MCP tool, case A of the template
`tests/sowing/test_weather.py`	20 tests, no network: a recorded response and fake transports
`tests/sowing/data/open_meteo_parakou.json`	Open-Meteo response recorded at Parakou on 28 November 2026, 14 days
`scripts/record_open_meteo.py`	Records that response again
`scripts/call_weather.py`	Calls the tool twice through MCP and times it
Inputs
Parameter	Type	Meaning
`latitude`	number	-90 to 90
`longitude`	number	-180 to 180
`days`	integer	1 to 14, default 14
Output
`structured_content.values`: one `ForecastValue` per day and variable, in
this order: all days of `precipitation_sum` (mm), then `temperature_2m_max`
(°C), then `temperature_2m_min` (°C). `as_of` is the forecast day, in local
time at the point. `source` is `Open-Meteo, CC BY 4.0`
(https://open-meteo.com/). The text read by the model gives one line per day
and the attribution "Weather data by Open-Meteo.com".
A bad request, an unreachable API or a missing value returns an explicit
error (`is_error`), never an invented value (ENF-03).
Example
```bash
uv run python scripts/call_weather.py --latitude 9.34 --longitude 2.63 --days 3
```
Result on 28 November 2026, from Kelyan's laptop. The script asks
Open-Meteo live, so the values change every day; the times and the line
"Open-Meteo asked 1 time(s)" should stay close:
```text
first call: 0.432 s
second call: 0.007 s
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
Cache
Each answer is kept 3 hours in memory (`CACHE_SECONDS`): Open-Meteo
updates its models every few hours, and the free API allows fewer than
10,000 calls a day (`docs/legal/terms-of-use.md`). The cache key rounds
latitude and longitude to 0.01 degree, which makes fixed cells of about
1 km: two points in the same cell share an entry, but two close points on
either side of a cell boundary make two calls. The cache is lost when the
server restarts.
Response time
Measured on 28 November 2026 on Kelyan's laptop (Intel Core i5-8365U,
16 GB, home connection), with `scripts/call_weather.py`:
Call	Time
First call through MCP, Open-Meteo asked over the network	0.432 s
Second call through MCP, from the cache	0.007 s
Open-Meteo alone, 14 days (`scripts/record_open_meteo.py`)	1.16 s
Under the 3-second limit of ENF-01. The network time depends on the
connection; the cache removes it for 3 hours. Open-Meteo is given at most
2.5 s (`TIMEOUT_SECONDS`): past that, the tool returns an explicit error
rather than a late answer.
Deviations from the template
One more field: each value is a `ForecastValue`, the common
`SourcedValue` plus `variable`, because rain and the two temperatures would
otherwise be told apart only by their unit.
A list: the tool returns a list of values in `structured_content`,
not a single `SourcedValue`, as the sprint 2 plan allows.
Own server file: `weather_mcp_server.py` rather than a shared
`mcp_server.py`, so that it does not collide with the Sowing tools of
team 1.
Limits
Forecast, not observation: the further the day, the less reliable. No
uncertainty is given, because Open-Meteo's free daily forecast gives none.
Nothing in the tool depends on the zone (EF-01): the point is a parameter,
and days are counted in the point's own time zone (`timezone=auto`).
Free API for non-commercial use only; a deployment beyond the project
needs a paid plan (`docs/legal/terms-of-use.md`).
 
### Files
 
| File | Role |
| --- | --- |
| `weather.py` | `parse_forecast` (pure) and `OpenMeteoClient` (HTTP call and cache) |
| `weather_mcp_server.py` | The MCP tool, case A of the template |
| `tests/sowing/test_weather.py` | 19 tests, no network: a recorded response and fake transports |
| `tests/sowing/data/open_meteo_parakou.json` | Open-Meteo response recorded at Parakou on 28 November 2026, 14 days |
| `scripts/record_open_meteo.py` | Records that response again |
| `scripts/call_weather.py` | Calls the tool twice through MCP and times it |
 
### Inputs
 
| Parameter | Type | Meaning |
| --- | --- | --- |
| `latitude` | number | -90 to 90 |
| `longitude` | number | -180 to 180 |
| `days` | integer | 1 to 14, default 14 |
 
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
 
Result on 28 November 2026, from Kelyan's laptop. The script asks
Open-Meteo live, so the values change every day; the times and the line
"Open-Meteo asked 1 time(s)" should stay close:
 
```text
first call: 0.432 s
second call: 0.007 s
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
10,000 calls a day (`docs/legal/terms-of-use.md`). Two points closer than
0.01 degree (about 1 km) share an entry. The cache is lost when the server
restarts.
 
### Response time
 
Measured on 28 November 2026 on Kelyan's laptop (Intel Core i5-8365U,
16 GB, home connection), with `scripts/call_weather.py`:
 
| Call | Time |
| --- | --- |
| First call through MCP, Open-Meteo asked over the network | 0.432 s |
| Second call through MCP, from the cache | 0.007 s |
| Open-Meteo alone, 14 days (`scripts/record_open_meteo.py`) | 1.16 s |
 
Under the 3-second limit of ENF-01. The network time depends on the
connection; the cache removes it for 3 hours.
 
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
- Nothing in the tool depends on the zone (EF-01): the point is a parameter,
  and days are counted in the point's own time zone (`timezone=auto`).
- Free API for non-commercial use only; a deployment beyond the project
  needs a paid plan (`docs/legal/terms-of-use.md`).
 