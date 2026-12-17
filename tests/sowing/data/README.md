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

## Crop suitability: maps around Kandi and the hand-computed cases

`suitability/` holds the three maps of `crop_suitability`, cut from the zone
maps of 2026-12-17 around the centre of Kandi (11.2104 N, 2.9665 E), with the
file names of the zone profile. Used by `tests/sowing/test_suitability.py`
and by the example call of `crop_suitability` in
`src/agritech/sowing/README.md`.

| File | Content | Source and licence |
| --- | --- | --- |
| `suitability/isdasoil_ph_0_20_zone_a.tif` | soil pH 0-20 cm, mean and standard deviation, 76 x 74 pixels of 30 m (plus or minus 0.01 degree) | iSDAsoil open maps, iSDA, CC BY 4.0 (`docs/data/isdasoil.md`) |
| `suitability/chirps_v3_annual_mean_1981_2010.tif` | mean annual rainfall 1981-2010 and years kept, 4 x 4 pixels of 0.05 degree | CHIRPS v3, CC BY 4.0 (`docs/data/chirps.md`) |
| `suitability/era5_land_t2m_may_oct_1981_2010.tif` | mean 2 m temperature May-October 1981-2010, 4 x 4 cells of 0.1 degree | ERA5-Land, Copernicus Climate Change Service, CC BY 4.0; contains modified Copernicus Climate Change Service information (`docs/data/era5-land.md`) |

`suitability_cases.csv`: the 10 cases computed by hand for CA-04 (computation
part), one per row, with the working of each score in the last column.
