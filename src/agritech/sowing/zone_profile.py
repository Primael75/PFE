"""Zone profile: the place parameters of a zone, read from config/zones/ (EF-01)."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from agritech.core.tool_output import Source
from agritech.sowing.onset import OnsetCriterion
from agritech.sowing.window import WindowSettings

DEFAULT_PROFILE = (
    Path(__file__).resolve().parents[3] / "config" / "zones" / "zone-a.yaml"
)


class ZoneProfile(BaseModel):
    """The part of a profile the Sowing tools need."""

    model_config = ConfigDict(frozen=True)

    id: str
    communes: tuple[str, ...]
    onset_criterion: OnsetCriterion
    rainfall: Source
    rainfall_file_pattern: str
    boundaries_file: str
    sowing_window: WindowSettings

    def find_commune(self, name: str) -> str | None:
        """Commune as spelled in the profile, ignoring case ("kandi" -> "Kandi")."""
        wanted = name.strip().casefold()
        return next((c for c in self.communes if c.casefold() == wanted), None)

    def rainfall_file(self, year: int) -> str:
        return self.rainfall_file_pattern.format(year=year)


def load_zone_profile(path: Path = DEFAULT_PROFILE) -> ZoneProfile:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    rainfall = raw["sources"]["rainfall"]
    return ZoneProfile(
        id=raw["zone"]["id"],
        communes=tuple(name for names in raw["communes"].values() for name in names),
        onset_criterion=OnsetCriterion(**raw["onset_criterion"]),
        rainfall=Source(name=rainfall["name"], url=rainfall.get("url")),
        rainfall_file_pattern=rainfall["file_pattern"],
        boundaries_file=raw["sources"]["boundaries"]["file"],
        sowing_window=_window_settings(raw),
    )


def _window_settings(raw: dict) -> WindowSettings:
    section = raw["sowing_window"]
    # The second method is the profile criterion with a few values changed.
    second = OnsetCriterion(**(raw["onset_criterion"] | section["second_onset_method"]))
    return WindowSettings(
        first_year=section["reference_years"]["first"],
        last_year=section["reference_years"]["last"],
        end_percentile=section["end_percentile"],
        risk_days=section["risk_days"],
        max_dry_spell_days=section["max_dry_spell_days"],
        min_years=section["min_years"],
        second_onset=second,
    )
