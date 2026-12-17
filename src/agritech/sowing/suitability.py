"""Crop suitability at a point: the EcoCrop limiting-factor model (EF-12).

Domain code, no I/O except reading the crop requirements file. Each factor
(soil pH, annual rainfall, growing-season temperature) gets a score from 0 to
1 against the crop's EcoCrop ranges: 1 inside the optimal range, 0 outside
the absolute range, linear in between. The crop score is the lowest factor
score (Liebig's law of the minimum), as in the EcoCrop model
(Ramirez-Villegas et al., 2013, Agricultural and Forest Meteorology 170,
67-78).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, NonNegativeFloat, model_validator

from agritech.core.tool_output import Interval, Source, SourcedValue

DEFAULT_REQUIREMENTS = (
    Path(__file__).resolve().parents[3] / "config" / "crops" / "ecocrop.yaml"
)

# Factor names are the keys of config/crops/ecocrop.yaml.
FACTORS = ("soil_ph", "rainfall_mm", "temperature_c")


class Range(BaseModel):
    """EcoCrop absolute and optimal range of one factor."""

    model_config = ConfigDict(frozen=True)

    absolute_min: float
    optimal_min: float
    optimal_max: float
    absolute_max: float

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if not (
            self.absolute_min
            <= self.optimal_min
            <= self.optimal_max
            <= self.absolute_max
        ):
            raise ValueError("expected absolute_min <= optimal <= absolute_max")
        return self


class CropRequirements(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    scientific_name: str
    ecocrop_id: int
    url: str
    soil_ph: Range
    rainfall_mm: Range
    temperature_c: Range
    # Record the rainfall range comes from, when it is not `ecocrop_id`.
    rainfall_ecocrop_id: int | None = None


class Conditions(BaseModel):
    """What the place offers, in the units of the EcoCrop ranges."""

    model_config = ConfigDict(frozen=True)

    soil_ph: float
    soil_ph_sd: NonNegativeFloat = Field(description="one standard deviation")
    rainfall_mm: NonNegativeFloat
    temperature_c: float


@dataclass(frozen=True)
class CropScore:
    crop: str
    score: float
    low: float  # with the soil pH one standard deviation away
    high: float
    limiting: tuple[str, ...]  # factors at the crop score; empty when it is 1
    factors: dict[str, float]


def factor_score(value: float, r: Range) -> float:
    """1 in the optimal range, 0 outside the absolute range, linear in between."""
    if r.optimal_min <= value <= r.optimal_max:
        return 1.0
    if value <= r.absolute_min or value >= r.absolute_max:
        return 0.0
    if value < r.optimal_min:
        return (value - r.absolute_min) / (r.optimal_min - r.absolute_min)
    return (r.absolute_max - value) / (r.absolute_max - r.optimal_max)


def factor_range(low: float, high: float, r: Range) -> tuple[float, float]:
    """Lowest and highest score of a factor whose value lies in [low, high]."""
    # The score rises, stays at 1, then falls: its lowest value is at an end
    # of the interval, its highest at an end or on the optimal plateau.
    ends = (factor_score(low, r), factor_score(high, r))
    top = 1.0 if low <= r.optimal_max and high >= r.optimal_min else max(ends)
    return min(ends), top


def crop_score(conditions: Conditions, crop: CropRequirements) -> CropScore:
    """Score of one crop at a place, its limiting factors and its range."""
    values = {
        "soil_ph": conditions.soil_ph,
        "rainfall_mm": conditions.rainfall_mm,
        "temperature_c": conditions.temperature_c,
    }
    factors = {
        name: factor_score(values[name], getattr(crop, name)) for name in FACTORS
    }
    score = min(factors.values())
    limiting = () if score == 1.0 else tuple(n for n in FACTORS if factors[n] == score)
    others = min(factors[n] for n in FACTORS if n != "soil_ph")
    ph_low, ph_high = factor_range(
        conditions.soil_ph - conditions.soil_ph_sd,
        conditions.soil_ph + conditions.soil_ph_sd,
        crop.soil_ph,
    )
    return CropScore(
        crop=crop.id,
        score=score,
        low=min(ph_low, others),
        high=min(ph_high, others),
        limiting=limiting,
        factors=factors,
    )


class SuitabilityValue(SourcedValue):
    """A condition of the place, or the score of one crop."""

    # "soil_ph", "rainfall_mm" or "temperature_c" for a condition; "score"
    # for a crop.
    kind: str
    crop: str | None = None
    # Factors at the crop score; empty when it is 1 or for a condition.
    limiting: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class Layer:
    """Where a condition comes from."""

    source: Source
    as_of: date


UNITS = {"soil_ph": "pH", "rainfall_mm": "mm/year", "temperature_c": "degrees C"}


def suitability_values(
    conditions: Conditions,
    crops: Mapping[str, CropRequirements],
    layers: Mapping[str, Layer],
) -> list[SuitabilityValue]:
    """The three conditions of the place, then the score of every crop."""
    ph, sd = conditions.soil_ph, conditions.soil_ph_sd
    values = [
        SuitabilityValue(
            kind="soil_ph",
            value=round(ph, 1),
            unit=UNITS["soil_ph"],
            source=layers["soil_ph"].source,
            as_of=layers["soil_ph"].as_of,
            uncertainty=Interval(low=round(ph - sd, 1), high=round(ph + sd, 1)),
        ),
        SuitabilityValue(
            kind="rainfall_mm",
            value=round(conditions.rainfall_mm),
            unit=UNITS["rainfall_mm"],
            source=layers["rainfall_mm"].source,
            as_of=layers["rainfall_mm"].as_of,
        ),
        SuitabilityValue(
            kind="temperature_c",
            value=round(conditions.temperature_c, 1),
            unit=UNITS["temperature_c"],
            source=layers["temperature_c"].source,
            as_of=layers["temperature_c"].as_of,
        ),
    ]
    # A score is as recent as the newest map it uses.
    as_of = max(layer.as_of for layer in layers.values())
    for crop in crops.values():
        result = crop_score(conditions, crop)
        values.append(
            SuitabilityValue(
                kind="score",
                crop=crop.id,
                value=round(result.score, 2),
                unit="score 0-1",
                source=_crop_source(crop),
                as_of=as_of,
                uncertainty=Interval(
                    low=round(result.low, 2), high=round(result.high, 2)
                ),
                limiting=list(result.limiting),
            )
        )
    return values


def _crop_source(crop: CropRequirements) -> Source:
    name = f"FAO EcoCrop, {crop.scientific_name}, record {crop.ecocrop_id}"
    if crop.rainfall_ecocrop_id is not None:
        name += f" (rainfall: record {crop.rainfall_ecocrop_id})"
    name += (
        "; EcoCrop limiting-factor model (Ramirez-Villegas et al., 2013), "
        "applied to the soil pH, rainfall and temperature of the place"
    )
    return Source(name=name, url=crop.url)


def load_requirements(path: Path = DEFAULT_REQUIREMENTS) -> dict[str, CropRequirements]:
    """EcoCrop ranges of the project crops, from config/crops/ecocrop.yaml."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    crops = {}
    for crop_id, entry in raw["crops"].items():
        record = entry.get("rainfall_record") or {}
        crops[crop_id] = CropRequirements(
            id=crop_id,
            scientific_name=entry["scientific_name"],
            ecocrop_id=entry["ecocrop_id"],
            url=entry["url"],
            soil_ph=Range(**entry["soil_ph"]),
            rainfall_mm=Range(**entry["rainfall_mm"]),
            temperature_c=Range(**entry["temperature_c"]),
            rainfall_ecocrop_id=record.get("ecocrop_id"),
        )
    return crops
