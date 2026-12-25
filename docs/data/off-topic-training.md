# Off-topic training photos (diagnosis)

Photos that are not a leaf of the 4 CCMT crops (cashew, cassava, maize,
tomato), used to **train** the class `hors_sujet` (task F5, EF-16, CA-05).
They are distinct from the 100 photos of `off-topic-images.md`, which only
measure and are never used for training.

| Item | Value |
| --- | --- |
| Location | `downloads/off-topic-train/<category>/`, out of Git (`downloads/` is ignored) |
| Categories | `soil`, `other_plant`, `object`, `hand` |
| Gathered on | 18 to 25 December 2026 |
| Used by | `agritech.data.prepare_data --ood-dir downloads/off-topic-train --ood-holdout-dir downloads/off-topic` (25 December 2026); `hors_sujet` is split last, and the rows of the 22 crop classes were checked identical to those of `data_ccmt` |
| Measure photos kept apart | exact copies removed when chosen (MD5); near-copies checked against the 100 measure photos (below): 0 left |
| Checked by eye | no leaf of the 4 crops, no face, no personal document |

## Content and sources

| Category | Photos | Source | Licence | How they were chosen |
| --- | ---: | --- | --- | --- |
| `soil` | 250 | SoilClass, `train_data` split (the 25 measure photos come from `test_data`) | CC BY 4.0 | 50 per soil type (5 types), drawn at random (seed 42) |
| `other_plant` | 100 | Groundnut leaf dataset, 5 folders (healthy, rosette, rust, two leaf spots) | CC BY 4.0 | 20 per folder, drawn at random (seed 42); the 3 measure photos removed (MD5) |
| `other_plant` | 147 | A Database of Leaf Images, version 1, 12 species, healthy and diseased (22 folders) | CC BY 4.0 | 7 per folder, drawn at random (seed 42); the 22 measure photos removed (name, checked by MD5); 7 more removed as near-copies (below) |
| `object` | 250 | CORe50, 350 x 350 images: 50 domestic objects held in hand, 11 sessions indoors and outdoors | CC BY 4.0 | 5 per object, each from a different session, one frame per session drawn at random (seed 42), read from the archive |
| `hand` | 240 | HandGesture-5G: smartphone photos of five static hand gestures, hands only, no face | CC BY 4.0 | 48 per gesture, drawn at random (seed 42, then seed 43 for 3 photos lost to a name clash), JPEG only, reduced to 1,024 pixels at most |
| `hand` | 10 | Photos taken by the team in the field, converted from HEIC to JPEG (location data removed) | CC BY 4.0 (team) | one scene per photo |
| **Total** | **997** | | | |

When the splits were made, `prepare_data` removed 5 exact duplicates found
inside the source datasets (4 in HandGesture-5G, copies named `... 2.jpg`,
and 1 in the groundnut dataset): 992 photos are used, 694 / 149 / 149 in the
train, validation and test splits.

## Near-copies of the measure photos

Each training photo was compared with the 100 measure photos using the
visual fingerprint of `prepare_data` (dHash), with its threshold (a distance
of 4 or less out of 64). Seven photos were found, all from A Database of
Leaf Images and all of another species than the measure photo they matched:
probably false alarms, since that dataset shows each leaf alone on a plain
background. They were removed anyway and kept apart in
`downloads/off-topic-train-removed/`. After removal: 0 near-copies.

## Result

Retrained, recalibrated and measured on 25 December 2026: 3 false diagnoses
on the 100 measure photos, against 19 before (CA-05 met). See
`docs/trials/diagnosis-off-topic.md` and `docs/trials/diagnosis-calibration.md`.

## Limits

- **Hands:** 240 of the 250 come from one lab (Jahangirnagar University,
  Bangladesh, seven volunteers); only 10 are field photos
  of the team.
- **Other plants:** the photos of A Database of Leaf Images show one leaf on
  a plain background; the model could learn the background rather than the
  plant. The groundnut photos, taken in the field, partly balance this.
- **Objects:** domestic objects of an Italian lab, frames of short videos,
  not the tools or bags of a farm in Benin.
- **Soil:** SoilClass photos are taken a few seconds apart; none of the
  training photos is a near-copy of a measure photo.

### Citations

- SoilClass: Pan, S. (2026). *SoilClass: A Novel Image Dataset for Soil
  Classification*. Mendeley Data. https://doi.org/10.17632/6mx34nshm4.1
  (CC BY 4.0).
- Groundnut leaves: Castillo-Valdivieso, P. A. et al. (2024). *A novel
  groundnut leaf dataset for detection and classification of groundnut leaf
  diseases*. Mendeley Data. https://doi.org/10.17632/x6x5jkk873.2
  (CC BY 4.0).
- A Database of Leaf Images: Chouhan, S. S., Kaul, A., Singh, U. P., Jain, S.
  (2019). *A Database of Leaf Images: Practice towards Plant Conservation
  with Plant Pathology*. Mendeley Data. https://doi.org/10.17632/hb74ynkjcn.1
  (CC BY 4.0).
- CORe50: Lomonaco, V., Maltoni, D. (2017). *CORe50: a New Dataset and
  Benchmark for Continuous Object Recognition*. arXiv:1705.03550.
  https://vlomonaco.github.io/core50 (CC BY 4.0).
- HandGesture-5G: *HandGesture-5G: A Multi-View, Multi-Illumination
  Smartphone Image Dataset of Five Static Hand Gestures for Robust Computer
  Vision Research* (2026). Mendeley Data. https://doi.org/10.17632/wj25crzdbm.2
  (CC BY 4.0).
