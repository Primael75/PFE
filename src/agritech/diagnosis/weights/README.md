# Diagnosis model weights

The weights are kept out of Git (17 MB binary, ignored by `.gitignore`).
Download `best.pt` from the team's shared Drive, Diagnosis folder, into this
directory, or point `AGRITECH_DIAGNOSIS_MODEL` to it. Ask the Diagnosis team
for the link: it is not written here because the repository is public.

| File | Content | Produced by |
| --- | --- | --- |
| `best.pt` | Trained MobileNetV3-Large on the 22 CCMT classes; check the download against the SHA-256 of run1 in `../README.md` | `train.py`, run `run1`, Diagnosis team |
| `calibration.json` | `temperature` 0.6963 and `threshold` 0.6547, for the `best.pt` of run1 (SHA-256 `da24a99f…`); download it from the same Drive folder | `calibration.py`, 1 December 2026 (sprint 2, F1); see `docs/trials/diagnosis-calibration.md` |

Without `calibration.json`, the model never answers "uncertain".

Replacing `best.pt` on the Drive changes every diagnosis: announce it in a
pull request that updates this table, with the evaluation results of the new
weights in the description. New weights also need a new `calibration.json`.
