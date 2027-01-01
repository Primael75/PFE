# Test data: gbetche responses

`gbetche_responses.json`: responses of `https://gbetche.tech/api` recorded on
18 December 2026 for sentences 1, 4, 5, 7 and 10 of
`docs/trials/h-t6-traduction-fon.md` (`/api/translate`) and for the Fon text
of sentence 4 (`/api/speak`). Used by `tests/core/test_language.py`.

The audio is removed: gbetche publishes no licence for it. The tests put a
short silence in its place.
