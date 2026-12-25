# Maize Imagery Dataset - Tanzania (2024 version)

Maize leaf photos from Tanzania, used to test H-B: does the diagnosis model,
trained on CCMT (Ghana), stay reliable in another country? Plan:
`docs/trials/h-b-plan-analyse.md`.

| Item | Content |
| --- | --- |
| Title | Maize Imagery Dataset - Tanzania |
| Link | https://data.mendeley.com/datasets/fkw49mz3xs/1 |
| DOI | https://doi.org/10.17632/fkw49mz3xs.1 |
| Host | Mendeley Data, version 1 |
| Authors | Neema Mduma, Flavia Mayo (Nelson Mandela African Institution of Science and Technology) |
| Article | Mduma, N., Mayo, F. (2024). Updating "Machine learning imagery dataset for maize crop: A case of Tanzania" with expanded data to cover the new farming season. *Data in Brief*, 54, 110359. https://doi.org/10.1016/j.dib.2024.110359 |
| Licence | CC BY 4.0, checked on the Mendeley page on 4 December 2026 |
| Obligation | cite the authors (references above) |
| Country | Tanzania: Arusha, mainly farms of the Tanzania Agricultural Research Institute (TARI) |
| Collection | November 2022 to January 2023, with an iPhone XS Max, in the field |
| Role in the project | test of H-B only (one country outside Ghana, cut 3); never used to train the reference model |
| Location of the photos | out of Git |

## Content

| Class | Photos (article) | Archive | Common with CCMT |
| --- | ---: | --- | --- |
| Healthy | 3,073 | HEALTHY.zip, 2.34 GB | `maize_healthy` |
| MSV (maize streak virus) | 3,052 | MSV.zip, 2.4 GB | `maize_streak_virus` |
| MLN (maize lethal necrosis) | 3,231 | MLN.zip, 2.23 GB | none |
| **Total** | **9,356** | about 7 GB | |

Counts from the article, checked against the archives on 24 December 2026:
3,073, 3,052 and 3,231 photos, the same numbers.

## Why this version

Two versions of the Tanzanian maize dataset exist:

| | 2023 version | 2024 version (retained) |
| --- | --- | --- |
| Reference | Mduma, N., Laizer, H. (2023), *Data in Brief* 48, 109108; Harvard Dataverse, doi:10.7910/DVN/GDON8Q | above |
| Photos | 640 x 480, 2021, Arusha, Kilimanjaro, Manyara | full resolution, 2022-2023, Arusha |
| Licence of the data | not stated in the article (the article itself is CC BY 4.0) | CC BY 4.0 on the Mendeley page |

The specification cites the 2023 version. The 2024 version is retained
because its licence is checked and its photos are closer to a farmer's phone
photo.

## Preparation (sprint 3, before any measurement)

1. Download HEALTHY.zip, MSV.zip and MLN.zip from the Mendeley page, out of
   the Git repository.
2. Prepare the splits with `agritech.data.prepare_data`, as for CCMT: exact
   duplicates removed, near-duplicate groups kept in one split, 70 / 15 / 15
   per class, seed 42. The 70 % is the adaptation split of H-B, the last
   15 % the locked evaluation split.
3. Record here, before any measurement: counts per class and split, number
   of duplicates and of unreadable photos, SHA-256 of the evaluation split.

## Preparation results (25 December 2026, sprint 3, task F6)

Done before any measurement: no model was run on these photos.

| Item | Value |
| --- | --- |
| Archives | `HEALTHY.zip`, `MSV.zip` and `MLN.zip`, downloaded on 20 December 2026 from the Mendeley page (version 1) |
| SHA-256 of `HEALTHY.zip` | `1d7932d934ae8e45281f45a2b1457605d4f7c6b9f8a7b22caab2ccc51e33d6ab` |
| SHA-256 of `MSV.zip` | `9e8ea3bb248d4b26efc78678641e77384372e4b31fe939b7ba4bd178350dd6d9` |
| SHA-256 of `MLN.zip` | `1bbc8a48d4e2b71283f4802e7250fec37c29ff38e71157db6357d8e03aff320e` |
| Location of the photos | `downloads/maize-tanzania/Maize/<class>/`, out of Git; the folder `Maize/` lets `prepare_data` recognise the crop |
| Location of the splits | `downloads/maize-tanzania-splits/`, out of Git |
| Command | `uv run python -m agritech.data.prepare_data --root downloads/maize-tanzania --out downloads/maize-tanzania-splits`, default settings (15 % validation, 15 % test, seed 42, near-duplicate distance 4) |
| Exact duplicates | 0 |
| Unreadable photos | 0 |
| Near-duplicate groups | 51, the largest with 65 photos; each group is kept in one split |
| SHA-256 of the evaluation split (`test.csv`, read-only) | `f7e0eab67487812dbc630387a7be165cd34ed77ecf269d564cfe63e1fb4b6181` |

| Class (`prepare_data`) | Class in CCMT | Adaptation (train) | Validation | Evaluation (test, locked) | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| `maize_healthy` | `maize_healthy` | 2,151 | 456 | 466 | 3,073 |
| `maize_msv` | `maize_streak_virus` | 2,133 | 463 | 456 | 3,052 |
| `maize_mln` | none | 2,262 | 486 | 483 | 3,231 |
| **Total** | | **6,546** | **1,405** | **1,405** | **9,356** |

The class names come from the folder names: `maize_msv` is the class
`maize_streak_virus` of CCMT, to be mapped when H-B is measured (sprint 4).
The evaluation split stays locked until that measure; any later change shows
in its SHA-256.

## Points of attention

- Only 2 classes are common with CCMT; MLN is unknown to the model.
- Photos much larger than the CCMT 400 x 400 squares, taken with one phone
  model.
- The labels come from the authors; they are not checked again here.
