"""French to Fon rendering, text and voice: checks and decisions (ADR-0003).

French is the reference: it is always returned, and the Fon text is added only
when every check passes. No I/O here: translation and voice come from a
`LanguageProvider`, an adapter such as `gbetche.py`.
"""

import logging
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Literal, Protocol

from agritech.core.tool_output import Source, SourcedValue

logger = logging.getLogger(__name__)

FRENCH_SOURCE = Source(name="texte français d'origine")

# Shown to the user, hence in French.
NOTICE_PERSONAL_DATA = (
    "Réponse en français : le texte semble contenir une donnée personnelle, "
    "il n'a pas été envoyé au service de traduction."
)
NOTICE_MONTH = "Réponse en français : la traduction en fon peut perdre le nom des mois."
NOTICE_NUMBER_WORD = (
    "Réponse en français : un nombre écrit en lettres ne peut pas être vérifié en fon."
)
NOTICE_UNAVAILABLE = (
    "Réponse en français : le service de traduction en fon est indisponible."
)
NOTICE_NOT_LOCAL = (
    "Réponse en français : la traduction venait d'un service tiers non accepté."
)
NOTICE_NUMBERS = (
    "Réponse en français : les chiffres de la traduction en fon ne correspondent "
    "pas à ceux du texte français."
)
NOTICE_DISABLED = "Réponse en français : le rendu en fon est désactivé."
NOTICE_VOICE_FIGURES = (
    "Pas de voix : le texte en fon contient des chiffres, que la voix prononce mal."
)
NOTICE_NO_VOICE = "Pas de voix : aucun texte en fon accepté."
NOTICE_VOICE_UNAVAILABLE = "Pas de voix : le service de voix en fon est indisponible."


class LanguageProviderError(Exception):
    """The provider failed: network, timeout, error or unreadable response."""


@dataclass(frozen=True)
class Translation:
    text: str
    # False when the text went through a third party (ADR-0003, decision 6).
    local: bool


@dataclass(frozen=True)
class Voice:
    audio: bytes
    mime: str


@dataclass(frozen=True)
class ReviewedAbilities:
    """What a Fon speaker's review has shown a provider does correctly.

    The defaults are the strict rules: an adapter relaxes one only after a
    review, without any change in this module.
    """

    keeps_month_names: bool = False
    voice_reads_figures: bool = False
    # Fon words accepted for a figure, for example {"tɛ́nwe": "7"}.
    number_words: Mapping[str, str] = field(default_factory=dict)


class LanguageProvider(Protocol):
    """The only interface between this module and a translation service."""

    source: Source
    abilities: ReviewedAbilities

    def translate(self, french: str) -> Translation: ...

    def speak(self, fon: str) -> Voice: ...


class FonRendering(SourcedValue):
    """`value` is in `language`; `french` always holds the reference text."""

    value: str
    unit: str = "text"
    language: Literal["fon", "fr"]
    french: str
    notice: str | None = None  # why there is no Fon text, or no voice
    voice_available: bool = False


@dataclass(frozen=True)
class VoiceResult:
    voice: Voice | None
    notice: str | None = None


_SPACES = " \u00a0\u2009\u202f"
_NUMBER = re.compile(
    r"(?:(?<![\w.,])[-\u2212])?"
    rf"(?:\d{{1,3}}(?:[{_SPACES}.]\d{{3}})+(?!\d)(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
)
_THOUSANDS_DOT = re.compile(r"\.(?=\d{3}(?!\d))")

_MONTH = re.compile(
    r"\b(?:janvier|janv|f[ée]vrier|f[ée]vr|mars|avril|avr|mai|juin|juillet|juil"
    r"|ao[uû]t|septembre|octobre|oct|novembre|nov|d[ée]cembre|d[ée]c)\b",
    re.IGNORECASE,
)
# "un" and "une" are left out: they are articles far more often than numbers.
_NUMBER_WORD = re.compile(
    r"\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze"
    r"|quinze|seize|vingts?|trente|quarante|cinquante|soixante|cents?|mille"
    r"|millions?|milliards?)\b",
    re.IGNORECASE,
)

# A safety net, not a guarantee: names cannot be recognised, the caller must
# leave them out. Doubtful cases stay in French, which is harmless.
_PERSONAL_DATA = (
    re.compile(r"\S+@\S+\.\w+"),
    re.compile(r"\+\d[\d .\-]{6,}\d"),
    re.compile(r"(?<!\d)\d{2}(?:[ .\-\u00a0\u202f]\d{2}){3,}(?!\d)"),
    re.compile(r"(?<!\d)\d{8,}(?!\d)"),
    re.compile(
        r"\d[.,]\d{2,}\s*°?\s*[NS]?\s*[,;]\s*(?:longitude\s*)?[-\u2212]?\d{1,3}[.,]\d{2,}",
        re.IGNORECASE,
    ),
)


def _numbers(text: str) -> list[str]:
    tokens = _NUMBER.findall(text)
    return [re.sub(f"[{_SPACES}]", "", t).replace("\u2212", "-") for t in tokens]


def numbers_match(
    french: str, fon: str, number_words: Mapping[str, str] | None = None
) -> bool:
    """True when both texts hold the same numbers, in the same order.

    Only a thousands separator may differ (`90 000` and `90.000`). The order
    matters: two swapped prices would otherwise go unnoticed.
    """
    fon = unicodedata.normalize("NFC", fon)
    for word, digits in (number_words or {}).items():
        word = unicodedata.normalize("NFC", word)
        fon = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", digits, fon)
    expected, found = _numbers(french), _numbers(fon)
    return len(expected) == len(found) and all(
        e in (f, _THOUSANDS_DOT.sub("", f))
        for e, f in zip(expected, found, strict=True)
    )


def french_only(french: str, notice: str, as_of: date) -> FonRendering:
    """The fallback: the French text unchanged, with the reason."""
    return FonRendering(
        value=french,
        language="fr",
        french=french,
        notice=notice,
        source=FRENCH_SOURCE,
        as_of=as_of,
    )


def _refusal_before_sending(french: str, abilities: ReviewedAbilities) -> str | None:
    french = unicodedata.normalize("NFC", french)  # keeps "maïs" apart from "mai"
    if any(pattern.search(french) for pattern in _PERSONAL_DATA):
        return NOTICE_PERSONAL_DATA
    if not abilities.keeps_month_names and _MONTH.search(french):
        return NOTICE_MONTH
    if _NUMBER_WORD.search(french):
        return NOTICE_NUMBER_WORD
    return None


def render_fon(french: str, provider: LanguageProvider, as_of: date) -> FonRendering:
    """Render a French answer in Fon, or return the French with a notice."""
    notice = _refusal_before_sending(french, provider.abilities)
    if notice is None:
        try:
            translation = provider.translate(french)
        except LanguageProviderError as error:
            logger.warning("Translation failed: %s", error)
            notice = NOTICE_UNAVAILABLE
        else:
            notice = _refusal_after_translation(french, translation, provider.abilities)
    if notice is not None:
        # The text itself is never logged.
        logger.info("Fon refused: %s", notice)
        return french_only(french, notice, as_of)

    voice = provider.abilities.voice_reads_figures or not _has_digit(translation.text)
    return FonRendering(
        value=translation.text,
        language="fon",
        french=french,
        notice=None if voice else NOTICE_VOICE_FIGURES,
        voice_available=voice,
        source=provider.source,
        as_of=as_of,
    )


def _refusal_after_translation(
    french: str, translation: Translation, abilities: ReviewedAbilities
) -> str | None:
    if not translation.local:
        return NOTICE_NOT_LOCAL
    if not translation.text.strip():
        return NOTICE_UNAVAILABLE
    if not numbers_match(french, translation.text, abilities.number_words):
        return NOTICE_NUMBERS
    return None


def _has_digit(text: str) -> bool:
    return any(character.isdigit() for character in text)


def speak_fon(rendering: FonRendering, provider: LanguageProvider) -> VoiceResult:
    """Voice of an accepted Fon text. The rendering itself never changes."""
    if rendering.language != "fon" or not rendering.voice_available:
        return VoiceResult(voice=None, notice=rendering.notice or NOTICE_NO_VOICE)
    try:
        return VoiceResult(voice=provider.speak(rendering.value))
    except LanguageProviderError as error:
        logger.warning("Voice failed: %s", error)
        return VoiceResult(voice=None, notice=NOTICE_VOICE_UNAVAILABLE)
