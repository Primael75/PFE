# Plant health sheets in Fred's document module (EF-18)

Owner: Kelyan (team 2). Task K2, sprint 2. Checks that the Diagnosis agent
can find the right sheet for each class, the source of its advice (EF-18).

## Loading

- Done on 4 December 2026 by Kelyan, on the team's Fred instance.
- Team **Agritech**, team corpus, library **"Fiches phytosanitaires"**.
- **18 files loaded**: the 18 sheets of `docs/plant-health/` (one per disease
  or pest class; `README.md` and `sources.md` left out). All 18 show the status
  "Terminé" (processed), with no error. 563.7 KB used in the team's storage.

## Method

- Search through Fred's chat, not the file list: the "Rechercher" box of the
  library filters files by name, so it would find `cassava_mosaic.md` from
  the words of its name without reading any sheet. The chat searches the
  content, as the Diagnosis agent will.
- Agent: **Custom assistant** with document search, library "Fiches
  phytosanitaires" selected, model **Mistral Small 4**.
- One new conversation per search, so that a search does not influence the
  next one.
- Query: the display name of the sheet followed by "symptoms and what to
  do", in English like the sheets.
- Noted: the sources cited under the answer, in the order Fred numbers them
  (1, 2, 3); each card shows the file name without its extension. The
  verdict reads the first one.

## Results

| N° | Class | Query | Sources cited, in order | Right sheet first |
| --- | --- | --- | --- | --- |
| 01 | `cashew_anthracnose` | Cashew anthracnose symptoms and what to do | `cashew_anthracnose`, `cashew_anthracnose`, `cashew_anthracnose` | yes |
| 02 | `cashew_gumosis` | Cashew gummosis symptoms and what to do | `cashew_gumosis`, `cashew_gumosis` | yes |
| 03 | `cashew_leaf_miner` | Cashew leaf miner symptoms and what to do | `cashew_leaf_miner`, `cashew_leaf_miner` | yes |
| 04 | `cashew_red_rust` | Cashew red rust symptoms and what to do | `cashew_red_rust`, `cashew_red_rust` | yes |
| 05 | `cassava_bacterial_blight` | Cassava bacterial blight symptoms and what to do | `cassava_green_mite`, `cassava_bacterial_blight`, `cassava_bacterial_blight` | no, rank 2 |
| 06 | `cassava_brown_spot` | Cassava brown leaf spot symptoms and what to do | `cassava_brown_spot`, `cassava_brown_spot` | yes |
| 07 | `cassava_green_mite` | Cassava green mite symptoms and what to do | `cassava_green_mite`, `cassava_green_mite`, `cassava_green_mite` | yes |
| 08 | `cassava_mosaic` | Cassava mosaic disease symptoms and what to do | `cassava_mosaic`, `cassava_mosaic`, `cassava_green_mite` | yes |
| 09 | `maize_grasshoper` | Grasshoppers on maize symptoms and what to do | `maize_grasshoper`, `maize_grasshoper` | yes |
| 10 | `maize_leaf_beetle` | Leaf beetles on maize symptoms and what to do | `maize_leaf_beetle`, `maize_leaf_beetle`, `maize_leaf_beetle` | yes |
| 11 | `maize_leaf_blight` | Maize leaf blight symptoms and what to do | `maize_leaf_blight` | yes |
| 12 | `maize_leaf_spot` | Maize leaf spot symptoms and what to do | `maize_leaf_spot`, `maize_leaf_spot` | yes |
| 13 | `maize_fall_armyworm` | Fall armyworm symptoms and what to do | `maize_fall_armyworm`, `maize_fall_armyworm` | yes |
| 14 | `maize_streak_virus` | Maize streak symptoms and what to do | `maize_streak_virus`, `maize_streak_virus` | yes |
| 15 | `tomato_leaf_blight` | Tomato leaf blight symptoms and what to do | `tomato_leaf_blight`, `tomato_leaf_blight`, `tomato_leaf_blight` | yes |
| 16 | `tomato_leaf_curl` | Tomato leaf curl symptoms and what to do | `tomato_leaf_curl`, `tomato_leaf_blight`, `tomato_leaf_curl` | yes |
| 17 | `tomato_septoria_leaf_spot` | Tomato septoria leaf spot symptoms and what to do | `tomato_septoria_leaf_spot`, `tomato_septoria_leaf_spot`, `tomato_septoria_leaf_spot` | yes |
| 18 | `tomato_verticulium_wilt` | Tomato verticillium wilt symptoms and what to do | `tomato_verticulium_wilt`, `tomato_verticulium_wilt` | yes |

## Verdict

- **17 of 18 classes find their sheet first.**
- **18 of 18 find it among the sources cited.**
- No search returned no source, and no sheet of another crop came out.

## Gap

- **05, `cassava_bacterial_blight`**: the first source is
  `cassava_green_mite`, and the right sheet comes 2nd and 3rd. The green
  mite sheet names bacterial blight in its "Confirmation" section, to tell
  the two apart, and both describe leaf symptoms and shoot tips that die
  back; this is the likely reason. The answer still drew on the right sheet
  twice out of three sources.
- The same closeness shows on 08 (`cassava_mosaic`, then `cassava_green_mite`
  3rd) and 16 (`tomato_leaf_curl`, then `tomato_leaf_blight` 2nd): neighbour
  sheets of the same crop come up as extra sources, never first.

## Observation for sprint 3

In the answer to 01 (cashew anthracnose), the agent added two measures that
the sheet does not contain ("consider resistant or tolerant varieties",
"remove severely diseased plants"). The search was right, but the answer went
beyond its source. The prompt of the Diagnosis agent (sprint 3) should tell
it to give only the sheet's measures, and the reference questions check this
with their `forbidden` items.

## Limits

- One query per class, in English, built from the sheet's own name. Farmers
  will ask in French and with their own words; the sprint 3 run of the
  reference questions will test that.
- The ranking is the one of the chat's document search with its default
  settings on 4 December 2026; another retrieval setting or model may rank
  differently.
- Results noted by hand from the screen.
