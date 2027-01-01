# H-T6: French to Fon translation with the gbetche API
 
Owner: Kelyan (team 2). Task K5, sprint 2. Feeds ADR-0003 (local language as
a shared capability in `src/agritech/core/`, M6) and the language tool that
Messan builds in sprint 3.
 
## Question
 
Is the gbetche API (`https://gbetche.tech/api`) reliable enough to become the
project's shared tool for French to Fon text and voice?
 
## Method
 
- Run on 2 December 2026 from Kelyan's laptop (home connection), with
  `scripts/trial_h_t6.py`, which follows the usage sheet written by Messan
  (28 November 2026).
- 10 farm advice sentences, chosen to be varied: short and long, with dates,
  prices and quantities, crop and pest names. No personal data.
- Each sentence: `POST /api/translate` (multipart form, `direction=fr-fon`,
  `text`). The script notes the translation, the `translator` field, the
  time, whether a voice came back (`audio_error` null and `audio_base64`
  present) and the `hints`. The voice is saved to
  `downloads/h-t6/phrase-NN.wav` (out of Git).
- Then `POST /api/speak` (`lang=fon`, `text`) on the first 3 translations,
  to read them aloud without translating them again.
- Each audio file was played. "Audible" means a clear, complete voice with no
  cut; the team has no Fon speaker, so the meaning of the translations was
  not checked.
- Terms of use: looked for on https://gbetche.tech.
## Results: `/api/translate`
 
| N° | Sentence (French) | Translation (Fon) | translator | Time (s) | Voice produced | Voice audible | hints or error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Semez le maïs après les premières pluies. | Mi dó nǔkún lɛ́ɛ hwenu e jǐ ɖaxó lɛ jɛ ayǐ gbɔn é. | local | 3.88 | yes | yes | none |
| 2 | Arrachez les plants de manioc malades. | Mi ɖè atín e ɖò azɔn jɛ wɛ lɛ é. | local | 2.86 | yes | yes | none |
| 3 | La chenille légionnaire attaque les feuilles du maïs. | Aglǔza sɔ́ja lɛ́ɛ ɖò nǔkún-kwín sín ama wɛ. | local | 3.16 | yes | yes | none |
| 4 | Le prix du maïs à Parakou est de 245 francs CFA le kilo. | Fɛ̌n ɔ́ sín xɔ ɖò Parakou ɔ́ nyí CFA 245 dó kilo ɖokpo. | local | 3.86 | yes | yes | none |
| 5 | Semez entre le 15 mai et le 10 juin. | Wě nǔkún sín azǎn 15gɔ́nmɛ káká yi jɛ azǎn 10kɔ́kànwá ɔ mɛ. | local | 4.09 | yes | yes | none |
| 6 | N'utilisez jamais un produit sans l'avis d'un technicien agricole. | Ma sɔ́ azɔ̌ ɔ́ dó alɔ mɛ nú azɔ̌watɔ́ gletoxo tɔn ɖé gbeɖé ó. | local | 4.60 | yes | yes | none |
| 7 | Il risque de ne pas pleuvoir pendant 7 jours après le semis. | È sixu ɖɔ jǐ kún ná ja nú azǎn tɛ́nwe ó ɖò gblé ɔ gudo. | local | 4.53 | yes | yes | none |
| 8 | Stockez vos sacs de maïs dans un endroit sec, sur des palettes, pour limiter les pertes. | Mi sɔ́ nùɖíɖó mitɔn lɛ́ɛ ɖó fí e xúxú é, ɖò xɛ́n jí, ɖŏ nù bú lɛ́n dín. | local | 6.72 | yes | yes | none |
| 9 | La photo montre peut-être la mosaïque du manioc ; faites confirmer le diagnostic par un technicien avant de traiter. | Foto ɔ sixu xlɛ́ nùɖíɖó e è ɖè ɖò manioc ɔ mɛ é; nɔ ɖɔ nú azɔxwínnɔ ɖé ɖɔ é ɖɔ xó dó nùjlɛ́n ɔ wu. | local | 8.38 | yes | yes | none |
| 10 | Si vous vendez 500 kilos de maïs à Malanville maintenant, vous gagnerez entre 90 000 et 110 000 francs CFA après le transport. | Nú a na sɛ̀n azɔ̌kwín kilo 500 dó Malanville din ɔ́, a na mɔ akwɛ CFA 90.000 kpo 110.000 kpo ɖò yiyi gudo. | local | 7.26 | yes | yes | none |
 
## Results: `/api/speak`
 
| Sentence | Time (s) | Voice produced | Error |
| --- | --- | --- | --- |
| 1 | 0.83 | yes | none |
| 2 | 0.70 | yes | none |
| 3 | 0.74 | yes | none |
 
## Verdict: succeeded
 
- **Translations**: 10 of 10, no HTTP 400 or 503 error.
- **Voices**: 10 of 10 produced and audible; `/api/speak` 3 of 3.
- **Translation time** (text and voice together): mean 4.93 s, max 8.38 s.
  Time grows with the length of the sentence: 2.86 to 4.60 s for one short
  sentence, 6.72 to 8.38 s for the three longest.
- **`/api/speak`**: mean 0.76 s, max 0.83 s.
- **Translator**: `local` for all 10 sentences; Google was never used, so no
  text left for a third-party translation service during this trial.
## Terms of use
 
No terms of use, legal notice or privacy page was found on
https://gbetche.tech on 2 December 2026. The API documents no rate limit and
no service level. With ENF-11 (dependency on a third-party service), the
project relies on a service with no written conditions: the ADR-0003 should
state it and plan a fallback (French text only) when the API is unreachable.
 
## Limits observed
 
- **Time**: with text and voice, every translation but one takes more than
  3 seconds, the ENF-01 limit for a tool. The language tool should not wait
  for the voice before giving the text, or should read the translated text
  with `/api/speak`, which answers in under a second.
- **Meaning not checked during the trial**: no Fon speaker checked the
  translations on 2 December. The review was done on 18 December 2026: see
  "Review by a Fon speaker" below.
- **Figures**: numbers stay as digits (`245`, `500`, `90.000`); `90 000`
  became `90.000`, with a dot as thousands separator. Whether the voice reads
  them correctly in Fon was not checked.
- **Reverse direction** (Fon to French): not tested; the exact value of
  `direction` is still unknown.
- **One run, one connection**: 13 calls on one evening; no load test.

## Review by a Fon speaker

Reviewer: Messan (AZINNONGBE Primael), Fon speaker. Date: 18 December 2026.
Text from the table above; voice regenerated with /api/speak on 18 December 2026.

| N° | Meaning of the text | Voice | Note |
| --- | --- | --- | --- |
| 1 | correct | correct | |
| 2 | partly correct, understandable | correct | "manioc" not rendered, "plants" rendered as trees |
| 3 | partly correct | correct | "chenille légionnaire" rendered as "military pig" |
| 4 | correct | figure misread | 245 badly pronounced |
| 5 | partly correct | figures misread | the months (May, June) are not in the Fon text |
| 6 | wrong | correct | the Fon says "never give work to a city worker" instead of "never use a product without a technician's advice" |
| 7 | correct | correct | "tɛ́nwe" means 7 and is well pronounced |
| 8 | correct | correct | |
| 9 | correct | correct | |
| 10 | correct apart from the figures | figures not judged, the rest correct | the reviewer does not know these numbers (500, 90.000, 110.000) in Fon |

gbetche version on 18 December 2026: `/api/status` gives none;
`https://gbetche.tech/openapi.json` gives `0.1.0`, which is also the default
of FastAPI, the framework it uses, so it may not change with an update.
