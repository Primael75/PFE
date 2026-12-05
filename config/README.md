# config

Configuration read by every brick, kept out of the code.

## zones/

One profile per zone (EF-01): communes, season onset criterion, crops and
data sources. Adding a zone means adding a file, without changing any
Python code (H-G, CA-02). `tests/config/test_zone_profile.py` checks every
profile: unique communes, complete criterion, ordered ranges, licensed
sources.

| File | Zone | Status |
| --- | --- | --- |
| `zones/zone-a.yaml` | Northern Benin, 27 communes north of 8.7 N | v1, to be reviewed |

## crops/

Crop requirements shared by every zone, from published references.
`tests/config/test_ecocrop.py` checks that each range is ordered and that
each record is cited in its data sheet.

| File | Content | Data sheet |
| --- | --- | --- |
| `crops/ecocrop.yaml` | FAO EcoCrop ranges (temperature, rainfall, soil pH, crop cycle) of maize, sorghum, cassava and cowpea | `docs/data/ecocrop-parameters.md` |
