# Data sheet: ERA5-Land monthly 2 m temperature

Mean temperature of the growing season at a point, for the crop suitability
tool (`crop_suitability`, EF-12): EcoCrop's temperature ranges are means over
the growing season.

| Field | Value |
| --- | --- |
| Producer | ECMWF for the Copernicus Climate Change Service (C3S) |
| Dataset | ERA5-Land monthly averaged data from 1950 to present, `reanalysis-era5-land-monthly-means`, https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-monthly-means |
| DOI | https://doi.org/10.24381/cds.68d2bb30 |
| Reference | Muñoz-Sabater et al. (2021), ERA5-Land: a state-of-the-art global reanalysis dataset for land applications, *Earth System Science Data* 13, 4349-4383, https://doi.org/10.5194/essd-13-4349-2021 (to check against the article before the final report) |
| Licence | **CC BY 4.0**: "Licence: CC-BY licence" on the dataset page, https://cds.climate.copernicus.eu/licences/cc-by, checked on 2026-12-17 |
| Licence obligation | credit, for a modified product: "Contains modified Copernicus Climate Change Service information [year]"; state that neither the European Commission nor ECMWF is responsible for any use (Licence to use Copernicus Products, section 5) |
| Access | Climate Data Store, free account, web form or the `cdsapi` client; the account is used for the download only, never by the tool |
| Variable | `2m_temperature` (short name `2t`), in Kelvin |
| Product | monthly averaged reanalysis |
| Grid | regular latitude-longitude, 0.1 degree (about 9 km over zone A) |
| Period | January 1950 to present, monthly; used here: **1981-2010**, the reference years of the zone profile |
| Nature | a reanalysis: a model constrained by observations, not a weather station at the point |

## Use in the project

1. One download for the zone, with the request written in
   `scripts/era5_land_temperature.py` (months: all, years 1981-2010, area of
   the zone plus 0.2 degree).
2. `scripts/era5_land_temperature.py` keeps the months of
   `growing_season_months` (zone A: May to October) and the reference years
   of the profile, averages them, and converts Kelvin to degrees Celsius
   (minus 273.15).
3. The result, `era5_land_t2m_may_oct_1981_2010.tif`, goes in
   `AGRITECH_SUITABILITY_DIR` (team Drive), outside Git.

The months of each band are read from the time tags that GDAL gives
(`GRIB_VALID_TIME` for GRIB, `NETCDF_DIM_<time>` and its units for NetCDF),
never from the band order (`src/agritech/data/era5.py`, tested).

## Limits

- **9 km grid:** one value for a whole cell; temperature varies slowly in
  zone A, unlike the soil, so the error is small next to the width of the
  EcoCrop ranges.
- **One season for every crop:** May to October fits the annual crops
  (cycles of 90 to 130 days); cassava stays in the field longer.

## Download of 2026-12-17

| Field | Value |
| --- | --- |
| Request | product monthly averaged reanalysis, variable 2m temperature, years 1981-2010, all months, time 00:00, area north 12.6, west 0.6, south 8.3, east 4.1, NetCDF, unarchived |
| File | `temp_era5.nc` (888 KB, NetCDF-4), outside Git |
| Content | 360 bands (30 years x 12 months), January 1981 to December 2010 read from `valid_time` (seconds since 1970-01-01); 36 x 44 cells of 0.1 degree; Kelvin |
| Result | `era5_land_t2m_may_oct_1981_2010.tif`: 180 months averaged (May to October), 23.1 to 29.7 degrees C; Karimama 29.1, Parakou 25.2, Natitingou 24.5 |
