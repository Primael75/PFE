"""French to Fon rendering without the network: recorded gbetche responses."""

import base64
import io
import json
import wave
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs

import httpx2
import pytest
from fastapi.testclient import TestClient
from fastmcp import Client

from agritech.core import language_api
from agritech.core.gbetche import TIMEOUT_SECONDS, GbetcheClient
from agritech.core.language import (
    NOTICE_DISABLED,
    NOTICE_MONTH,
    NOTICE_NOT_LOCAL,
    NOTICE_NUMBER_WORD,
    NOTICE_NUMBERS,
    NOTICE_PERSONAL_DATA,
    NOTICE_UNAVAILABLE,
    NOTICE_VOICE_FIGURES,
    NOTICE_VOICE_UNAVAILABLE,
    ReviewedAbilities,
    Translation,
    Voice,
    numbers_match,
    render_fon,
    speak_fon,
)
from agritech.core.tool_output import Source

RECORDED = json.loads(
    (Path(__file__).parent / "data" / "gbetche_responses.json").read_text("utf-8")
)
TODAY = date(2026, 12, 18)
PRICE_FR = RECORDED["translate"]["4"]["source_text"]
PRICE_FON = RECORDED["translate"]["4"]["target_text"]


def silence() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b"\0" * 320)
    return buffer.getvalue()


class FakeGbetche:
    """Answers with a recorded sentence, changed by a test when needed."""

    def __init__(self, sentence: int = 1, speak: dict | None = None, **changes):
        self.french = RECORDED["translate"][str(sentence)]["source_text"]
        self.translation = RECORDED["translate"][str(sentence)] | changes
        audio = base64.b64encode(silence()).decode()
        self.voice = RECORDED["speak"] | {"audio_base64": audio} | (speak or {})
        self.requests: list[httpx2.Request] = []
        self.client = GbetcheClient(transport=httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        speaking = request.url.path == "/api/speak"
        return httpx2.Response(200, json=self.voice if speaking else self.translation)

    def render(self):
        return render_fon(self.french, self.client, TODAY)


def failing_client(answer) -> GbetcheClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if isinstance(answer, Exception):
            raise answer
        return answer

    return GbetcheClient(transport=httpx2.MockTransport(handler))


# Text: accepted


def test_correct_translation_is_accepted_with_its_french():
    fake = FakeGbetche(1)
    result = fake.render()
    assert result.language == "fon"
    assert result.value == RECORDED["translate"]["1"]["target_text"]
    assert result.french == fake.french
    assert result.source.name == "gbetche, traduction locale"
    assert result.as_of == TODAY
    assert result.notice is None


def test_thousands_separator_is_accepted():
    result = FakeGbetche(10).render()
    assert "90 000" in result.french
    assert "90.000" in result.value
    assert result.language == "fon"


# Text: French returned


def assert_french(result, french: str, notice: str) -> None:
    assert (result.value, result.french) == (french, french)
    assert result.language == "fr"
    assert result.notice == notice
    assert result.voice_available is False


@pytest.mark.parametrize(
    "fon",
    [
        PRICE_FON.replace("245", "254"),
        PRICE_FON.replace("245", ""),
        PRICE_FON + " 10",
    ],
    ids=["altered", "missing", "added"],
)
def test_changed_number_returns_french(fon: str):
    assert_french(FakeGbetche(4, target_text=fon).render(), PRICE_FR, NOTICE_NUMBERS)


def test_figure_written_as_a_word_in_fon_returns_french():
    fake = FakeGbetche(7)
    assert "tɛ́nwe" in fake.translation["target_text"]
    assert_french(fake.render(), fake.french, NOTICE_NUMBERS)


@pytest.mark.parametrize(
    ("french", "notice"),
    [
        (RECORDED["translate"]["5"]["source_text"], NOTICE_MONTH),
        ("Récolte prévue en Août.", NOTICE_MONTH),
        ("Semez avant le 3 déc. au plus tard.", NOTICE_MONTH),
        ("Vendez deux sacs.", NOTICE_NUMBER_WORD),
        ("Appelez le 01 97 12 34 56.", NOTICE_PERSONAL_DATA),
        ("Appelez le +229 0197123456.", NOTICE_PERSONAL_DATA),
        ("Écrivez à quelqu.un@example.org.", NOTICE_PERSONAL_DATA),
        ("Champ situé à 11.2104, 2.9665.", NOTICE_PERSONAL_DATA),
    ],
)
def test_refused_french_is_never_sent(french: str, notice: str):
    fake = FakeGbetche()
    assert_french(render_fon(french, fake.client, TODAY), french, notice)
    assert fake.requests == []


def test_mais_is_not_the_month_of_may():
    # Decomposed accents: "mai" followed by a combining diaeresis.
    fake = FakeGbetche(1)
    result = render_fon("Semez le mai\u0308s.", fake.client, TODAY)
    assert result.language == "fon"


@pytest.mark.parametrize("translator", ["google", None])
def test_translator_other_than_local_is_refused(translator: str | None):
    fake = FakeGbetche(1, translator=translator)
    assert_french(fake.render(), fake.french, NOTICE_NOT_LOCAL)


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.ConnectError("no network"),
        httpx2.ReadTimeout("too slow"),
        httpx2.Response(503, json={"detail": "busy"}),
        httpx2.Response(200, text="not JSON"),
        httpx2.Response(200, json=[]),
        httpx2.Response(200, json={}),
        httpx2.Response(200, json={"target_text": " ", "translator": "local"}),
    ],
    ids=["network", "timeout", "http", "text", "list", "no-field", "empty"],
)
def test_failure_returns_french(answer):
    result = render_fon(PRICE_FR, failing_client(answer), TODAY)
    assert_french(result, PRICE_FR, NOTICE_UNAVAILABLE)


def test_timeout_is_twenty_seconds():
    assert TIMEOUT_SECONDS == 20
    assert GbetcheClient()._client.timeout == httpx2.Timeout(20)


# Numbers


@pytest.mark.parametrize(
    ("french", "fon", "same"),
    [
        ("90 000", "90.000", True),
        ("90\u202f000", "90000", True),
        ("1 250 000", "1.250.000", True),
        ("1250", "1.250", True),
        ("2,5 kg", "2,5 kg", True),
        ("2,5 kg", "2.5 kg", False),
        ("1.250 t", "1250 t", False),
        ("90 000", "90,000", False),
        ("-2 °C", "2 °C", False),
        ("245 puis 300", "300 ... 245", False),
        ("15 et 10", "15gɔ́nmɛ 10kɔ́kànwá", True),
    ],
)
def test_numbers_match(french: str, fon: str, same: bool):
    assert numbers_match(french, fon) is same


# What is sent


def test_only_the_expected_fields_are_sent():
    fake = FakeGbetche(1)
    speak_fon(fake.render(), fake.client)
    translate, speak = fake.requests
    body = translate.content.decode()
    assert body.count("Content-Disposition") == 2
    assert 'name="direction"' in body
    assert 'name="text"' in body
    assert fake.french in body
    assert parse_qs(speak.content.decode()) == {
        "lang": ["fon"],
        "text": [fake.translation["target_text"]],
    }


# Voice


def test_voice_of_an_accepted_text_without_digits():
    fake = FakeGbetche(1)
    result = speak_fon(fake.render(), fake.client)
    assert result.voice == Voice(audio=silence(), mime="audio/wav")
    assert result.notice is None


def test_no_voice_when_the_fon_contains_a_digit():
    fake = FakeGbetche(4)
    rendering = fake.render()
    assert (rendering.language, rendering.value) == ("fon", PRICE_FON)
    assert rendering.voice_available is False
    assert rendering.notice == NOTICE_VOICE_FIGURES
    assert speak_fon(rendering, fake.client).voice is None
    assert len(fake.requests) == 1  # the translation only


def test_no_voice_for_a_french_fallback():
    fake = FakeGbetche(1, translator="google")
    assert speak_fon(fake.render(), fake.client).voice is None
    assert len(fake.requests) == 1


@pytest.mark.parametrize(
    "speak",
    [
        {"audio_error": "down"},
        {"audio_base64": ""},
        {"audio_base64": "not base64!"},
        {"audio_mime": "text/html"},
    ],
)
def test_voice_failure_leaves_the_text_intact(speak: dict):
    fake = FakeGbetche(1, speak=speak)
    rendering = fake.render()
    before = rendering.model_copy(deep=True)
    result = speak_fon(rendering, fake.client)
    assert result.voice is None
    assert result.notice == NOTICE_VOICE_UNAVAILABLE
    assert rendering == before


# Another provider, without any change in language.py


class ReviewedProvider:
    source = Source(name="another tool")
    abilities = ReviewedAbilities(
        keeps_month_names=True,
        voice_reads_figures=True,
        number_words={"tɛ́nwe": "7"},
    )

    def __init__(self, fon: str):
        self.fon = fon

    def translate(self, french: str) -> Translation:
        return Translation(text=self.fon, local=True)

    def speak(self, fon: str) -> Voice:
        return Voice(audio=b"voice", mime="audio/wav")


@pytest.mark.parametrize("sentence", ["4", "5", "7"])
def test_a_reviewed_provider_relaxes_the_provisional_rules(sentence: str):
    recorded = RECORDED["translate"][sentence]
    provider = ReviewedProvider(recorded["target_text"])
    rendering = render_fon(recorded["source_text"], provider, TODAY)
    assert rendering.language == "fon"
    assert rendering.source.name == "another tool"
    assert speak_fon(rendering, provider).voice is not None


# HTTP service


@pytest.fixture
def service(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("AGRITECH_FON_ENABLED", raising=False)
    monkeypatch.setenv("AGRITECH_LANGUAGE_ORIGINS", "http://localhost:5173")

    def start(fake: FakeGbetche) -> TestClient:
        monkeypatch.setattr(language_api, "provider", fake.client)
        return TestClient(language_api.create_app())

    return start


def test_service_gives_the_text_then_the_voice(service):
    fake = FakeGbetche(1)
    http = service(fake)
    answer = http.post("/language/fon", json={"text": fake.french}).json()
    assert (answer["language"], answer["french"]) == ("fon", fake.french)
    assert len(fake.requests) == 1  # the text does not wait for the voice
    voice = http.get(f"/language/fon/{answer['voice_id']}/voice")
    assert voice.headers["content-type"] == "audio/wav"
    assert voice.content == silence()


def test_service_gives_no_voice_id_for_figures_or_french(service):
    for fake in (FakeGbetche(4), FakeGbetche(1, translator="google")):
        answer = service(fake).post("/language/fon", json={"text": fake.french}).json()
        assert answer["voice_id"] is None
        assert answer["french"] == fake.french
        assert answer["notice"]


def test_service_reports_a_missing_or_failed_voice(service):
    fake = FakeGbetche(1, speak={"audio_error": "down"})
    http = service(fake)
    assert http.get("/language/fon/unknown/voice").status_code == 404
    answer = http.post("/language/fon", json={"text": fake.french}).json()
    voice = http.get(f"/language/fon/{answer['voice_id']}/voice")
    assert voice.status_code == 503
    assert voice.json()["detail"] == NOTICE_VOICE_UNAVAILABLE


@pytest.mark.parametrize("value", ["0", "false", "No", "OFF"])
def test_fon_can_be_switched_off(service, monkeypatch, value: str):
    monkeypatch.setenv("AGRITECH_FON_ENABLED", value)
    fake = FakeGbetche(1)
    answer = service(fake).post("/language/fon", json={"text": fake.french}).json()
    assert (answer["language"], answer["notice"]) == ("fr", NOTICE_DISABLED)
    assert fake.requests == []


def test_an_empty_switch_keeps_fon_on(service, monkeypatch):
    # .env.example leaves the variable empty.
    monkeypatch.setenv("AGRITECH_FON_ENABLED", "")
    fake = FakeGbetche(1)
    answer = service(fake).post("/language/fon", json={"text": fake.french}).json()
    assert answer["language"] == "fon"


def test_only_the_configured_origin_is_allowed(service):
    http = service(FakeGbetche(1))
    for origin, allowed in (
        ("http://localhost:5173", "http://localhost:5173"),
        ("http://elsewhere.test", None),
    ):
        response = http.post(
            "/language/fon", json={"text": "Semez."}, headers={"Origin": origin}
        )
        assert response.headers.get("access-control-allow-origin") == allowed


@pytest.mark.anyio
async def test_only_the_text_route_is_a_tool(service):
    fake = FakeGbetche(4)
    service(fake)
    async with Client(language_api.mcp) as client:
        tools = await client.list_tools()
        result = await client.call_tool("render_in_fon", {"text": fake.french})
    assert [tool.name for tool in tools] == ["render_in_fon"]
    assert result.structured_content["value"] == PRICE_FON
    assert result.structured_content["french"] == fake.french


def test_mcp_is_served_next_to_the_api(service):
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    headers = {"Accept": "application/json, text/event-stream"}
    with service(FakeGbetche(1)) as http:
        response = http.post("http://localhost/mcp", json=call, headers=headers)
    assert response.status_code == 200
    assert "render_in_fon" in response.text
