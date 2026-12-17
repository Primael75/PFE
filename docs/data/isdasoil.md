# Data sheet: iSDAsoil v2 soil properties

Soil properties at a point, for the "what to sow" axis (EF-12): acidity,
texture, organic matter and nitrogen.

| Field | Value |
| --- | --- |
| Producer | iSDA (Innovative Solutions for Decision Agriculture) |
| Page | https://www.isda-africa.com/isdasoil/ |
| Licence | CC BY 4.0, "All data are freely available under a Creative Commons Attribution 4.0 International License", checked on the iSDAsoil FAQ on 2026-11-24 |
| Licence obligation | cite iSDA as the source; no citation wording is given on the FAQ |
| Access | REST API `https://api.isda-africa.com`, account required: `POST /login` (form, one-hour token), then `GET /isdasoil/v2/soilproperty?lon=&lat=&depth=&property=` |
| Resolution | 30 m, depths 0-20 cm and 20-50 cm |
| Nature | **predictions** of a machine-learning model trained on about 100,000 soil samples taken across Africa over several decades, with satellite and climate covariates; not laboratory analyses. Each value comes with 50 %, 68 % and 90 % confidence intervals |
| Date of the data | **2021**, publication of the maps (Hengl et al. 2021, *Scientific Reports*), not the date of a sample: this is the `as_of` of every iSDAsoil value. Exact publication day and sampling period: to read in the "Data" section of the article (open access) |
| API use | **personal use only**: a professional account is needed for a service such as an MCP tool (see "Open points") |
| Used here | `ph`, `clay_content` (%), `carbon_organic` (g/kg), `nitrogen_total` (g/kg), with the 90 % interval |
| Code | `src/agritech/data/isdasoil.py`, run by `scripts/ht5_isdasoil.py` |

## Behaviour of the API, as observed on 2026-11-21

- `property` takes **one value per call**: a repeated parameter returns only
  the last property. Three points, two depths and four properties make 24
  calls.
- `ph` has no unit (`unit: null`).
- For some pH values every interval is returned as 0 to 0, which does not
  contain the value. The code treats it as **no uncertainty** and logs it,
  instead of reporting a false interval.
- Each property is a list, even with one element.

## Open maps, used by `crop_suitability` (A4)

Team 1 decision (17 December 2026): the soil tool reads the **open maps**,
cut once for the zone, not the API (personal use only). Checked on
2026-12-17:

| Field | Value |
| --- | --- |
| Access | public bucket `s3://isdasoil` (region us-west-2), no account: https://isdasoil.s3.amazonaws.com/ ; page https://registry.opendata.aws/isdasoil/ |
| Licence | CC BY 4.0 (registry page and iSDAsoil FAQ); citation asked by the registry: "iSDAsoil was accessed on DATE from https://registry.opendata.aws/isdasoil" |
| File | `soil_data/ph/ph.tif`, one cloud-optimised GeoTIFF for Africa (about 28 GB), with its description `soil_data/ph/ph.json` |
| Grid | EPSG:3857 (Web Mercator), 30 m; a point in latitude and longitude is projected first |
| Bands | 1 `mean_0_20`, 2 `mean_20_50`, 3 `stdev_0_20`, 4 `stdev_20_50` (`ph.json`); 8-bit, no data 255 |
| Conversion | `"back-transformation": "x/10"` in `ph.json`: a stored 64 is pH 6.4 |
| Date of the data | files of the bucket dated 22 and 23 April 2021 (listing of the bucket): `as_of` 2021-04-22 |
| Cut for zone A | `scripts/isdasoil_ph_crop.py`: the window of the 27 communes plus 0.05 degree, bands 1 and 3, converted to pH, 11,789 x 15,212 pixels, 87 MB; 179,278,861 pixels with a value out of 179,334,268 (99.97 %), pH 4.4 to 7.5; read in about 2.5 minutes on 2026-12-17 |
| Check | the point of Parakou (9.35 N, 2.6167 E) read in the full map: 64, 64, 3, 3, that is pH 6.4 at both depths, standard deviation 0.3 |

The cut file stays outside Git, in `AGRITECH_SUITABILITY_DIR` (team Drive),
with the name given in `config/zones/zone-a.yaml` (`crop_suitability`).

## Open points

- **The API account is for personal use.** H-T5 (24 calls, once, for a
  trial) fits it; the MCP tool reads the open maps instead (section above).
- `as_of`: the publication day of the article is not recorded; the open
  maps carry the date of their files (2021-04-22).
