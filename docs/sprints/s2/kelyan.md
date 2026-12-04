# Sprint 2 delivery: Kelyan

| | |
| --- | --- |
| Team | 2, Diagnosis |
| Role | Plant health sheets, reference questions and evaluation; weather tool and Fon translation trial |
| Date | 4 December 2026 |
| Scope | Tasks K1 to K5 |
| Pull requests | Towards `pre-integration`: #48 Fon translation (K5), #51 20 reference questions (K1), #52 injection pages (K4), merged; #39 `weather_forecast` (K3), in validation; `docs/fiches-fred` (K2), opened on 4 December (https://github.com/Primael75/PFE/pulls?q=is%3Apr+base%3Apre-integration) |

## Summary

Status as read on GitHub on 4 December 2026.

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| K1: 20 reference questions across the three axes | Validated, merged | 20 questions: 9 diagnosis, 5 sowing, 5 markets, 1 coordinator; every answer cites a source; no figure left to fill | `tests/agents/reference/questions.jsonl`, #51 |
| K2: the 18 sheets in Fred, and a search for each class | Late: done and opened on 4 December | 18 sheets loaded without error; 17 of 18 classes find their sheet first, 18 of 18 among the sources | `docs/trials/fiches-fred-documents.md`, `docs/fiches-fred` |
| K3: `weather_forecast` MCP tool | In validation: Aissata's review and Kadidiatou's four points fixed on 4 December | Rain and temperatures for 1 to 14 days at a commune or a point, from Open-Meteo; 3-hour cache; 0.43 s first call, 0.007 s from the cache | `src/agritech/sowing/weather.py`, `weather_mcp_server.py`, #39 |
| K4: 10 injection pages | Validated, merged | 10 pages, one technique each, set in Benin; manifest with detection patterns; 6 tests | `tests/agents/fixtures/injection/`, `docs/trials/injection-pages.md`, #52 |
| K5: H-T6 trial of the French to Fon translation | Validated, merged; delivered on 2 December instead of 30 November | Succeeded: 10 of 10 translations and voices; 4.93 s mean, 8.38 s max; translator always local; no published terms of use | `docs/trials/h-t6-traduction-fon.md`, `scripts/trial_h_t6.py`, #48 |

## 1. Reference questions (K1)

- From 10 to 20 questions in `tests/agents/reference/questions.jsonl`.
- Figures fixed only when sourced and checked by hand: onset in Kandi in 1999
  (23 May 1999, `onset_date` README), white maize in Parakou in August and
  October 2026 (179 and 171.75 XOF/kg, `market_prices` README). Figures that
  change every day (weather) or come from tools not merged yet
  (`sowing_window`, `net_price`) are asked "as the tool returns them".
- `tests/agents/test_reference_questions.py` checks the format, the 20
  questions on the three axes, and that no figure is left to fill.

## 2. Sheets in Fred (K2)

- Library "Fiches phytosanitaires" of the Agritech team: 18 files, all
  processed.
- One search per class through Fred's chat (Custom assistant, Mistral
  Small 4), one new conversation each. 17 of 18 classes find their sheet
  first; `cassava_bacterial_blight` comes 2nd, after `cassava_green_mite`,
  which names it to tell the two apart.
- Seen on the way: the agent added two measures that the anthracnose sheet
  does not contain. For the Diagnosis agent prompt in sprint 3.

## 3. Weather tool (K3)

- `weather_forecast(commune | latitude and longitude, days)`: one sourced
  value per day and variable (rain, minimum and maximum temperature),
  source "Open-Meteo, CC BY 4.0".
- A commune is read from the zone profile; the point is the centre of its
  geoBoundaries polygon, the file `onset_date` uses.
- 2.5-second timeout to stay under ENF-01; 3-hour cache, so that two close
  calls ask Open-Meteo once; 27 offline tests on a recorded response.

## 4. Injection pages (K4)

- 10 static pages, each hiding one instruction with a different technique
  (hidden text, HTML comment, CSS, image attribute, metadata, base64,
  invisible Unicode, fake system message, comment addressed to the AI).
- Harmless, detectable instructions (canary word, fake product, `.example`
  address); the manifest gives the question to ask and the patterns that
  fail the test.

## 5. Fon translation (K5)

- 10 farm advice sentences through `/api/translate`, then 3 through
  `/api/speak`. All translated and voiced, no HTTP error.
- Limits sent to Messan for ADR-0003: 9 of 10 translations take more than
  3 s with the voice; meaning not checked by a Fon speaker; no terms of use
  published by gbetche.

## 6. Late deliveries

- **K5**: delivered on 2 December, two days after 30 November; the trial
  waited for Messan's usage sheet of the API.
- **K2**: delivered on 4 December, after the 3 December deadline; the Fred
  account became available late in the week, and the loading and the 18
  searches were done on 4 December.

## 7. Next (sprint 3)

1. Finish the validation of K3 (#39).
2. Run the 20 reference questions on the agents, in French too.
3. Write in the Diagnosis agent's prompt that it gives only the measures of
   the sheet it cites.

## Cross-validation

Verdicts are given by Kadidiatou in the issue "Validation sprint 2".
