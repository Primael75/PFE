# ADR-0003 - Local language (French and Fon, text and voice) as a shared capability

- **Status:** accepted (team decision 8 of the J1 review, 24 November 2026)
- **Date:** 3 December 2026
- **Deciders:** project team (team 1 Sowing, team 2 Diagnosis, team 3 Markets)
- **Trial:** H-T6, `docs/trials/h-t6-traduction-fon.md` (task K5, Kelyan)

## Context

Deliverable v4.2 writes French only:

- ENF-04: "French simple" ("français simple") is the language of the
  applications;
- out of scope (section 3.4): "languages other than French; voice or
  WhatsApp channel".

At the J1 review, decision 8 set the language of the plant health sheets to
"Fon, with French", because the cooperatives' users read Fon or French
(`docs/sprints/s1/compte-rendu-j1.md`). The sprint 1 evaluation noted the
contradiction between this decision and the deliverable. The decision also
states how it is to be built: French to Fon, text and voice, as a shared
capability in `src/agritech/core/`.

All three axes produce text for the user (sowing advice, diagnosis, prices),
so each would need the same translation. The team has no Fon speaker and no
translation model of its own.

The H-T6 trial (2 December 2026) tested the gbetche API
(`https://gbetche.tech/api`) on 10 farm advice sentences:

| Measure | Result |
| --- | --- |
| `/api/translate` (`direction=fr-fon`), text and voice | 10 of 10 translated, 10 of 10 voices audible, no error |
| Time per sentence, text and voice | mean 4.93 s, max 8.38 s; above 3 s for 9 of 10 |
| `/api/speak` (`lang=fon`), voice of a given text | 3 of 3, mean 0.76 s, max 0.83 s |
| Translator used | `local` for all 10; Google never used |
| Terms of use | none found on https://gbetche.tech; no documented rate limit or service level |
| Meaning of the translations | not checked: no Fon speaker in the team |

## Decision

1. **French and Fon become a shared capability**, in `src/agritech/core/`,
   used by every axis. No axis translates on its own. Messan builds it in
   sprint 3.
2. **French stays the reference language.** Every tool works and answers in
   French; Fon is produced from the French text, never the other way round.
   When the translation fails or the service cannot be reached, the user gets
   the French text, with a short notice: never an empty answer, never a
   made-up translation (ENF-03).
3. **The first provider is the gbetche API**, behind one interface in
   `core/`, so that it can be replaced without changing the axes.
4. **Text first, voice separately.** The capability returns the Fon text
   without waiting for the voice; the voice is asked for afterwards with
   `/api/speak` (under 1 s in H-T6). This keeps the text within the time
   limits that the H-T6 times exceed when text and voice come together.
5. **Figures are checked, not trusted.** Every number of the French text
   (dates, prices, quantities) must be found unchanged in the Fon text;
   otherwise the French text is returned. In H-T6, `90 000` became `90.000`:
   the check must accept a thousands separator and nothing else. This keeps
   the rule "the language model never produces a number".
6. **Only `local` translations are used.** The API reports the translator
   (`translator` field). A translation made by another service (`google`)
   means the text left for a third party whose conditions are not ours: it is
   refused, and the French text is returned (ENF-11).
7. **No personal data is sent.** Only the advice text goes to the API: no
   name, telephone number or location of a user.

## Requirements changed

To carry into the next version of the deliverable:

| Item | Today (v4.2) | After this ADR |
| --- | --- | --- |
| ENF-04 | "French simple" | "French simple, and Fon (text and voice) through the shared language capability; French remains available in every case" |
| Out of scope (3.4) | "languages other than French; voice or WhatsApp channel" | "languages other than French and Fon; WhatsApp channel; Fon to French translation (not tested)" |
| ENF-11 | unchanged | applies to gbetche: its conditions of use must be found or obtained in writing before the pilot |

## Options considered

| Option | Why not |
| --- | --- |
| French only, as in v4.2 | Contradicts decision 8 and the users' languages |
| Each axis translates its own texts | Three copies of the same code and of the same checks; three places to fix |
| A local model (Meta MMS offers a Fon speech synthesis, project benchmark, doc 06) | Not tested; translation would still be missing; more work than the sprint 3 budget |
| **Shared capability on gbetche, French as reference** | Chosen: tested in H-T6, one place for checks and fallback |

## Consequences

- **Positive:** one capability for all axes; Fon text and voice for the users
  who read Fon; French always available.
- **Negative and risks:**
  - dependency on a third-party service with no written terms, no rate limit
    and no service level (ENF-11): the French fallback is mandatory, and the
    team asks gbetche for its conditions;
  - the meaning of the translations is not checked: before the agents use
    them, a native speaker must review at least the 10 sentences of H-T6, in
    particular crop and pest names (sentence 9 kept the French word
    "manioc");
  - whether the voice reads figures correctly in Fon is not known;
  - one evening, one connection, 13 calls: no load test.
- **To do (sprint 3):** the capability in `core/` with its tests (fallback,
  figure check, `translator` check), the review by a Fon speaker, a request
  for gbetche's conditions of use, the update of ENF-04 and of the out of
  scope list in the deliverable.

## References

- J1 review, decision 8: `docs/sprints/s1/compte-rendu-j1.md`.
- H-T6 trial and script: `docs/trials/h-t6-traduction-fon.md`,
  `scripts/trial_h_t6.py`.
- Deliverable v4.2: ENF-04, ENF-11, section 3.4 (out of scope).
- gbetche API: https://gbetche.tech/api; usage sheet written by Messan,
  28 November 2026.
