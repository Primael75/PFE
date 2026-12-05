# Off-topic images (diagnosis)

100 photos that are not a leaf of the 4 CCMT crops (cashew, cassava, maize,
tomato). They measure whether the diagnosis tool refuses to name a disease on
them (EF-16, CA-05: at most 5 false diagnoses on 100).

**These photos only measure.** They are never used to train or tune the model
or its threshold, and none is added, removed or replaced once measured. Any
change shows in the fingerprint below.

| Item | Value |
| --- | --- |
| Location | `downloads/off-topic/<category>/`, out of Git (`downloads/` is ignored) |
| Categories | `soil`, `hand`, `object`, `other_plant`, 25 photos each |
| Frozen on | 2 December 2026 |
| Fingerprint of the set | `669d081d796e4587492a981aae233dbbb5346045dd47eba7ceaa7db1553c6500` (`photo_set_sha256` written by `off_topic.py`) |
| Used by | `src/agritech/diagnosis/off_topic.py`, note `docs/trials/diagnosis-off-topic.md` |

## Content and sources

| Category | Photos | Source | Licence | How they were chosen |
| --- | ---: | --- | --- | --- |
| `soil` | 25 | SoilClass, `test_data` split, 5 soil types | CC BY 4.0 | 5 per type, drawn at random (seed 42) |
| `other_plant` | 25 | 22 from A Database of Leaf Images (several species, healthy and diseased) and 3 from the groundnut leaf dataset (files `groundnut_*`) | CC BY 4.0 | chosen before the final measurement; none replaced after it |
| `hand` | 25 | Photos and screenshots of photos taken by a team member | CC BY 4.0 (team) | one scene per photo, varied light and backgrounds |
| `object` | 25 | Photos taken by a team member | CC BY 4.0 (team) | one scene per photo, varied light and backgrounds |

None of the photos shows cashew, cassava, maize or tomato. No photo shows a
face or a personal document.

### Citations

- SoilClass: Pan, S. (2026). *SoilClass: A Novel Image Dataset for Soil
  Classification*. Mendeley Data. https://doi.org/10.17632/6mx34nshm4.1
  (CC BY 4.0). Phone photos taken by the authors.
- A Database of Leaf Images: Jain, S. et al. (2019). *A Database of Leaf
  Images: Practice towards Plant Conservation with Plant Pathology*. Mendeley
  Data. https://doi.org/10.17632/hb74ynkjcn.1 (CC BY 4.0). Photos taken by
  the authors.
- Groundnut leaves: Castillo-Valdivieso, P. A. et al. (2024). *A novel
  groundnut leaf dataset for detection and classification of groundnut leaf
  diseases*. Mendeley Data. https://doi.org/10.17632/x6x5jkk873.2
  (CC BY 4.0). Field photos taken by the authors.

## Sources rejected

- **PlantDoc** (GitHub, declared CC BY 4.0): its photos were collected on the
  web, and several come from paid image banks (Shutterstock, Alamy). The
  dataset's licence cannot cover photos its authors do not own. Its 25 photos
  were removed for this reason, before the final measurement.
- **MangoLeafBD** (Mendeley): CC BY-NC 3.0, non-commercial, excluded by the
  licence policy.
- Images found on the web without a known author.

## Limits

- **Soil**: the SoilClass file names are capture times a few seconds apart, so
  some photos may show the same soil sample from a slightly different angle.
- **Hands and objects**: several photos were sent through WhatsApp, which
  compresses them, and some are screenshots (PNG). After resizing to
  224 x 224 the effect is small, but these are not original camera files.
- **Other plants**: photos from datasets taken in India, not in Benin; the
  plants a farmer in Benin may photograph by mistake (okra, groundnut, weeds)
  are only partly covered. Most come from one dataset of photos taken indoors
  (22 of 25); groundnut, the most likely confusion in the field, has only 3.
- 25 photos per category: one error changes the rate of a category by 4
  points.