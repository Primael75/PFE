"""gbetche adapter: French to Fon text and Fon voice over HTTP (ADR-0003).

Only the advice text is sent. API described by https://gbetche.tech/openapi.json
and tried in docs/trials/h-t6-traduction-fon.md.
"""

import base64
import binascii

import httpx2

from agritech.core.language import (
    LanguageProviderError,
    ReviewedAbilities,
    Translation,
    Voice,
)
from agritech.core.tool_output import Source

API_URL = "https://gbetche.tech/api"
# Per wait (connection, then each read), not for the whole call. A translation takes 3 to 9 seconds,
# but a first call has taken 30: see the warm-up in the README.
TIMEOUT_SECONDS = 20.0


class GbetcheClient:
    source = Source(name="gbetche, traduction locale", url="https://gbetche.tech")
    # Strict rules, after the review of 18 December 2026 (H-T6).
    abilities = ReviewedAbilities()

    def __init__(self, transport: httpx2.BaseTransport | None = None):
        self._client = httpx2.Client(transport=transport, timeout=TIMEOUT_SECONDS)

    def close(self) -> None:
        self._client.close()

    def translate(self, french: str) -> Translation:
        # The response also carries a voice, which is dropped: only an accepted
        # text may be spoken, through `speak`.
        form = {"direction": (None, "fr-fon"), "text": (None, french)}
        body = self._post("translate", files=form)
        text = body.get("target_text")
        if not isinstance(text, str):
            raise LanguageProviderError("gbetche returned no translation")
        return Translation(text=text, local=body.get("translator") == "local")

    def speak(self, fon: str) -> Voice:
        body = self._post("speak", data={"lang": "fon", "text": fon})
        encoded, mime = body.get("audio_base64"), body.get("audio_mime")
        if body.get("audio_error") or not isinstance(encoded, str) or not encoded:
            raise LanguageProviderError("gbetche returned no voice")
        if not isinstance(mime, str) or not mime.startswith("audio/"):
            raise LanguageProviderError("gbetche returned no audio type")
        try:
            audio = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as error:
            raise LanguageProviderError("gbetche returned unreadable audio") from error
        return Voice(audio=audio, mime=mime)

    def _post(self, route: str, **form) -> dict:
        # Messages never quote the response: it may repeat the text sent.
        try:
            response = self._client.post(f"{API_URL}/{route}", **form)
        except httpx2.HTTPError as error:
            raise LanguageProviderError(
                f"gbetche is unreachable: {error.__class__.__name__}"
            ) from error
        if response.status_code != 200:
            raise LanguageProviderError(f"gbetche answered {response.status_code}")
        try:
            body = response.json()
        except ValueError as error:
            raise LanguageProviderError("gbetche did not return JSON") from error
        if not isinstance(body, dict):
            raise LanguageProviderError("gbetche returned an unexpected JSON")
        return body
