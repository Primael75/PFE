"""Zone profile: the place parameters of a zone, read from config/zones/ (EF-01)."""

from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from agritech.core.tool_output import Source
from agritech.sowing.date_check import CropCycle, SeasonEnd
from agritech.sowing.onset import OnsetCriterion
from agritech.sowing.window import WindowSettings

DEFAULT_PROFILE = (
    Path(__file__).resolve().parents[3] / "config" / "zones" / "zone-a.yaml"
)


class PlaceLayer(BaseModel):
    """One prepared map of the place: its file, source and data date."""

    model_config = ConfigDict(frozen=True)

    file: str
    source: Source
    as_of: date


class SuitabilitySettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    first_year: int
    last_year: int
    growing_season_months: tuple[int, ...] = Field(min_length=1)
    soil_ph: PlaceLayer
    rainfall: PlaceLayer
    temperature: PlaceLayer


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
    crop_suitability: SuitabilitySettings | None = None
    season_end: SeasonEnd | None = None
    crops: tuple[CropCycle, ...] = ()

    def find_crop(self, name: str) -> CropCycle | None:
        """Crop of the profile by id, ignoring case ("Maize" -> maize)."""
        wanted = name.strip().casefold()
        return next((c for c in self.crops if c.id == wanted), None)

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
        crop_suitability=_suitability_settings(raw),
        season_end=SeasonEnd(**raw["season_end"]) if "season_end" in raw else None,
        crops=tuple(
            CropCycle(id=c["id"], cycle_days=c["cycle_days"], source=c["source"])
            for c in raw.get("crops", [])
        ),
    )


def _suitability_settings(raw: dict) -> SuitabilitySettings | None:
    # A zone without this section has no crop suitability, not a wrong one.
    section = raw.get("crop_suitability")
    if section is None:
        return None
    layers = {
        name: PlaceLayer(
            file=section[name]["file"],
            source=Source(name=section[name]["name"], url=section[name].get("url")),
            as_of=section[name]["as_of"],
        )
        for name in ("soil_ph", "rainfall", "temperature")
    }
    return SuitabilitySettings(
        first_year=section["reference_years"]["first"],
        last_year=section["reference_years"]["last"],
        growing_season_months=tuple(section["growing_season_months"]),
        **layers,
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
