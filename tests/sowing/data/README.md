# Test data: real CHIRPS sample around Kandi, 1999

Used by `tests/sowing/test_onset.py` and by the example call of
`src/agritech/sowing/README.md`, so that the tool runs without the 45 yearly
files.

| File | Content | Source and licence |
| --- | --- | --- |
| `chirps/chirps_v3_benin_1999.tif` | CHIRPS v3 daily (rnl) of 1999, 365 bands, cropped to the 16 x 18 pixels around Kandi (every pixel touched by the commune, plus one) | Climate Hazards Center, UCSB, CC BY 4.0 (`docs/data/chirps.md`) |
| `boundaries/geoBoundaries-BEN-ADM2.geojson` | The Kandi polygon only | geoBoundaries gbOpen BEN ADM2, Public Domain |

The file names are those of the zone profile, so the tool reads them as it
reads the full data. Checked on 2026-11-28: the Kandi series read from this
sample is identical to the one read from the full 1999 file (147 pixels,
1,108.5 mm in the year).

## Daily rainfall of Parakou, 1981-2010

`rainfall_parakou_1981_2010.csv` (10,957 days, 308 KB): the Parakou rows of
the per-commune CSV written by `scripts/chirps_by_commune.py` from the 45
CHIRPS v3 yearly files (`docs/data/chirps.md`), for the reference years of
the sowing window. Used by `tests/sowing/test_window.py` and by the example
call of `sowing_window` in `src/agritech/sowing/README.md`. Same source and
licence as above (CHIRPS v3, CC BY 4.0).
