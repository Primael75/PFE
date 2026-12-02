"""H-T6 trial: translate 10 farm advice sentences into Fon with gbetche.

For each sentence, calls POST https://gbetche.tech/api/translate
(multipart form: direction=fr-fon, text), saves the voice to
downloads/h-t6/phrase-NN.wav and notes the translator, the time, whether
a voice came back, and the hints or error. Then reads three translations
aloud with /api/speak, without translating them again.

Writes downloads/h-t6/results.json and downloads/h-t6/results.md, a
Markdown table to paste into docs/trials/h-t6-traduction-fon.md once the
"intelligible" column is filled by listening. Audio files stay out of Git.

    uv run python scripts/trial_h_t6.py

Run it from a personal computer: filtered networks may block gbetche.tech.
"""

import base64
import json
import logging
import statistics
import time
from pathlib import Path

import httpx2

logger = logging.getLogger("trial_h_t6")

BASE_URL = "https://gbetche.tech/api"
OUT = Path("downloads/h-t6")
TIMEOUT_SECONDS = 60.0
SPEAK_COUNT = 3

# Short and long, with and without figures (dates, prices, quantities), with
# crop and pest names. No personal data.
SENTENCES = [
    "Semez le maïs après les premières pluies.",
    "Arrachez les plants de manioc malades.",
    "La chenille légionnaire attaque les feuilles du maïs.",
    "Le prix du maïs à Parakou est de 245 francs CFA le kilo.",
    "Semez entre le 15 mai et le 10 juin.",
    "N'utilisez jamais un produit sans l'avis d'un technicien agricole.",
    "Il risque de ne pas pleuvoir pendant 7 jours après le semis.",
    "Stockez vos sacs de maïs dans un endroit sec, sur des palettes, pour limiter les pertes.",
    (
        "La photo montre peut-être la mosaïque du manioc ; faites confirmer le diagnostic "
        "par un technicien avant de traiter."
    ),
    (
        "Si vous vendez 500 kilos de maïs à Malanville maintenant, vous gagnerez entre "
        "90 000 et 110 000 francs CFA après le transport."
    ),
]


def post(
    client: httpx2.Client, route: str, fields: dict[str, str]
) -> tuple[dict, float]:
    """POST a multipart form; return the JSON (or an error dict) and the time."""
    files = {name: (None, value) for name, value in fields.items()}
    started = time.perf_counter()
    try:
        response = client.post(f"{BASE_URL}/{route}", files=files)
    except httpx2.HTTPError as error:
        return {
            "error": f"{error.__class__.__name__}: {error}"
        }, time.perf_counter() - started
    elapsed = time.perf_counter() - started
    try:
        body = response.json()
    except ValueError:
        body = {"detail": response.text[:200]}
    if response.status_code != 200:
        return {"error": f"HTTP {response.status_code}: {body.get('detail')}"}, elapsed
    return body, elapsed


def save_voice(body: dict, path: Path) -> bool:
    if body.get("audio_error") or not body.get("audio_base64"):
        return False
    path.write_bytes(base64.b64decode(body["audio_base64"]))
    return True


def translate_all(client: httpx2.Client) -> list[dict]:
    rows = []
    for number, sentence in enumerate(SENTENCES, start=1):
        body, elapsed = post(
            client, "translate", {"direction": "fr-fon", "text": sentence}
        )
        wav = OUT / f"phrase-{number:02d}.wav"
        row = {
            "number": number,
            "sentence": sentence,
            "translation": body.get("target_text"),
            "translator": body.get("translator"),
            "seconds": round(elapsed, 2),
            "voice": save_voice(body, wav),
            "hints": body.get("hints"),
            "audio_error": body.get("audio_error"),
            "error": body.get("error"),
        }
        rows.append(row)
        logger.info(
            "%02d  %.2f s  translator=%s  voice=%s  %s",
            number,
            elapsed,
            row["translator"],
            "yes" if row["voice"] else "no",
            row["error"] or row["translation"],
        )
    return rows


def speak_some(client: httpx2.Client, rows: list[dict]) -> list[dict]:
    done = [row for row in rows if row["translation"]][:SPEAK_COUNT]
    results = []
    for row in done:
        body, elapsed = post(
            client, "speak", {"lang": "fon", "text": row["translation"]}
        )
        wav = OUT / f"speak-{row['number']:02d}.wav"
        voice = save_voice(body, wav)
        results.append(
            {
                "number": row["number"],
                "seconds": round(elapsed, 2),
                "voice": voice,
                "audio_mime": body.get("audio_mime"),
                "error": body.get("error"),
            }
        )
        logger.info(
            "speak %02d  %.2f s  voice=%s  %s",
            row["number"],
            elapsed,
            "yes" if voice else "no",
            body.get("error") or "",
        )
    return results


def cell(text: object) -> str:
    return "" if text is None else str(text).replace("|", "/").replace("\n", " ")


def markdown(rows: list[dict], speak: list[dict]) -> str:
    lines = [
        (
            "| N° | Sentence (French) | Translation (Fon) | translator | Time (s) "
            "| Voice produced | Voice intelligible | hints or error |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        note = row["error"] or row["audio_error"] or row["hints"]
        lines.append(
            f"| {row['number']} | {cell(row['sentence'])} | {cell(row['translation'])} "
            f"| {cell(row['translator'])} | {row['seconds']:.2f} "
            f"| {'yes' if row['voice'] else 'no'} | (listen) | {cell(note)} |"
        )
    lines += [
        "",
        "| Sentence | /api/speak time (s) | Voice produced | Error |",
        "| --- | --- | --- | --- |",
    ]
    for result in speak:
        lines.append(
            f"| {result['number']} | {result['seconds']:.2f} "
            f"| {'yes' if result['voice'] else 'no'} | {cell(result['error'])} |"
        )
    return "\n".join(lines) + "\n"


def summary(rows: list[dict], speak: list[dict]) -> dict:
    times = [row["seconds"] for row in rows if row["translation"]]
    return {
        "translations": sum(1 for row in rows if row["translation"]),
        "voices": sum(1 for row in rows if row["voice"]),
        "mean_seconds": round(statistics.mean(times), 2) if times else None,
        "max_seconds": max(times) if times else None,
        "translators": sorted(
            {str(row["translator"]) for row in rows if row["translator"]}
        ),
        "speak_voices": sum(1 for result in speak if result["voice"]),
        "speak_calls": len(speak),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for noisy in ("httpx", "httpx2"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    OUT.mkdir(parents=True, exist_ok=True)
    with httpx2.Client(timeout=TIMEOUT_SECONDS) as client:
        rows = translate_all(client)
        speak = speak_some(client, rows)
    result = {"summary": summary(rows, speak), "translate": rows, "speak": speak}
    (OUT / "results.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (OUT / "results.md").write_text(markdown(rows, speak), encoding="utf-8")
    logger.info("Summary: %s", result["summary"])
    logger.info("Written to %s (results.md, results.json, .wav files)", OUT)


if __name__ == "__main__":
    main()
