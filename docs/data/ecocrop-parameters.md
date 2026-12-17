# Data sheet: EcoCrop requirements of the project crops

Owner: Kadidiatou (task KD3, sprint 2). Review: Aissata.
Used by: the crop suitability tool of team 1 (task A4, sprint 3).

| Field | Value |
| --- | --- |
| Source | FAO EcoCrop database: https://ecocrop.apps.fao.org/ecocrop/srv/en/home |
| Records | One data sheet per crop, listed below |
| Checked on | 2026-12-02 |
| Machine-readable copy | `config/crops/ecocrop.yaml` (same values) |
| Licence | General FAO terms of use (non-commercial use, cite FAO), met by the project; see ADR-0006 |

## What EcoCrop gives

For each factor, EcoCrop gives two ranges:

- **absolute**: outside it, the crop does not survive;
- **optimal**: inside it, the crop grows best.

Temperature is the mean temperature during the growing season, in °C.
Rainfall is the total that EcoCrop labels "annual", in mm. Soil pH is
measured in water. The crop cycle is the number of days from sowing to
harvest, for all varieties of the species.

## Values

| Crop | Factor | Absolute min | Optimal min | Optimal max | Absolute max | Source |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Maize (*Zea mays*) | Temperature (°C) | 10 | 18 | 33 | 47 | [EcoCrop 2175](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2175) |
| Maize | Rainfall (mm) | 400 | 600 | 1200 | 1800 | EcoCrop 2175 |
| Maize | Soil pH | 4.5 | 5.0 | 7.0 | 8.5 | EcoCrop 2175 |
| Sorghum (*Sorghum bicolor*) | Temperature (°C) | 8 | 22 | 35 | 40 | [EcoCrop 48747](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=48747) |
| Sorghum | Rainfall (mm) | 300 | 500 | 1000 | 3000 | [EcoCrop 1982](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=1982), sweet sorghum (limit 1) |
| Sorghum | Soil pH | 5.0 | 5.5 | 7.5 | 8.0 | EcoCrop 48747 |
| Cassava (*Manihot esculenta*) | Temperature (°C) | 10 | 20 | 29 | 35 | [EcoCrop 1420](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=1420) |
| Cassava | Rainfall (mm) | 500 | 1000 | 1500 | 5000 | EcoCrop 1420 |
| Cassava | Soil pH | 4.0 | 5.5 | 8.0 | 9.0 | EcoCrop 1420 |
| Cowpea (*Vigna unguiculata* ssp. *unguiculata*) | Temperature (°C) | 10 | 20 | 35 | 40 | [EcoCrop 10835](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=10835) |
| Cowpea | Rainfall (mm) | 400 | 600 | 1500 | 4100 | EcoCrop 10835 |
| Cowpea | Soil pH | 4.3 | 5.5 | 7.5 | 8.8 | EcoCrop 10835 |

## Crop cycle

| Crop | Minimum (days) | Maximum (days) | Source |
| --- | ---: | ---: | --- |
| Maize | 65 | 365 | EcoCrop 2175 |
| Sorghum | 90 | 300 | EcoCrop 48747 |
| Cassava | 180 | 365 | EcoCrop 1420 |
| Cowpea | 60 | 240 | EcoCrop 10835 |

## Limits

1. **Sorghum rainfall does not fit zone A.** Record 48747 gives an absolute
   maximum of 700 mm. Team 1 checked it against CHIRPS v3 (Aissata, 2
   December 2026, 27 communes, 1981 to 2025, 1,215 commune-years): the
   annual total is above 700 mm in 1,214 of them (lowest 663 mm, Karimama
   1983; median 1,143 mm), and the May to October total in 1,205. Used as
   is, A4 would rate sorghum unsuitable almost everywhere. EcoCrop's sweet
   sorghum record (1982) gives 300, 500, 1000 and 3000 mm; it is the only
   other *Sorghum bicolor* record of EcoCrop (list of names starting with
   "S", checked on 4 December 2026). Decision of team 1 (4 December 2026):
   the sorghum rainfall of this file comes from record 1982
   (`rainfall_record`), the other sorghum values stay those of 48747. It is
   temporary: record 1982 describes sweet sorghum, not the grain sorghum of
   zone A, and the median annual total of zone A (1,143 mm) is above its
   optimal maximum (1,000 mm). A4 checks it before relying on it.
   **A4 check (17 December 2026):** with record 1982, the rainfall score of
   sorghum on the mean annual rainfall 1981-2010 of each commune (CHIRPS v3,
   mean of the commune's pixels) runs from 0.83 (Ouake, 1,344 mm) to 1
   (Karimama, Malanville, Kandi, Banikoara, below 1,010 mm); 25 of the 27
   communes are above 1,000 mm, median 1,161 mm. With record 48747 every
   commune would score 0. Rainfall therefore lowers sorghum a little in the
   wettest communes and never rules it out: record 1982 is kept for
   `crop_suitability`, still as sweet sorghum, until a grain sorghum source
   is found.
2. **Species, not varieties.** The ranges cover every variety of a species:
   the maize cycle runs from 65 to 365 days. The local varieties of northern
   Benin are shorter; the season length in `config/zones/zone-a.yaml`
   (`cycle_days`, FAO crop information sheets) stays the reference for the
   sowing window.
3. **One source for pH.** The zone profile holds an `optimal_ph` per crop
   from other FAO sheets (for example 5.5 to 7.5 for maize, against 5.0 to
   7.0 here). Decision of team 1: crop requirements do not depend on the
   place, so in A4 this file becomes the single source of pH, and
   `optimal_ph` leaves `config/zones/zone-a.yaml` in the same pull request.
   The cowpea record 10835 also replaces the FAO "Bean" approximation of the
   zone profile.
4. **"Annual" rainfall.** EcoCrop labels its rainfall annual; with a single
   rainy season, as in zone A, the annual total and the season total are
   close, but not equal.
5. **Licence.** EcoCrop states no licence of its own, so the general FAO
   terms of use apply: use for research, teaching and non-commercial
   purposes, citing FAO as source. The project is non-commercial, so these
   terms are met. The FAO publications cited by `config/zones/zone-a.yaml`
   fall under the same terms. Decision recorded in ADR-0006.

## How to check a value

Open the data sheet link of the crop, section "Ecology" for temperature,
rainfall and pH, section "Cultivation" for the crop cycle. The YAML file
must hold the same numbers: `tests/config/test_ecocrop.py` checks its
structure and the order of the ranges.
