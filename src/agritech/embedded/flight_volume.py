"""Flight volume of the indoor space: a radius around home and a height.

Domain code, no I/O. It is the software check in front of the geofence and
height limit that PX4 enforces on the autopilot itself (see
`scripts/embedded_sitl.sh`).
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

EARTH_RADIUS_M = 6_371_008.8


@dataclass(frozen=True, slots=True)
class FlightVolume:
    home_latitude_deg: float
    home_longitude_deg: float
    max_radius_m: float
    max_height_m: float

    def __post_init__(self) -> None:
        for name in ("max_radius_m", "max_height_m"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive number, got {value!r}")

    def violation(self, action: str, parameters: Mapping[str, Any]) -> str | None:
        """Why the action would leave the volume, or None when it stays inside.

        A missing or non-numeric value is a violation: mavlink-mcp falls back
        to a 10 m take-off when the altitude is omitted, which is outside any
        indoor volume.
        """
        if action == "takeoff":
            return self._height_violation(parameters.get("altitude_m"), "altitude_m")
        if action == "goto_location":
            return self._point_violation(parameters)
        if action == "fly_mission":
            return self._mission_violation(parameters.get("waypoints"))
        return None

    def _mission_violation(self, waypoints: Any) -> str | None:
        if not isinstance(waypoints, list) or not waypoints:
            return "a mission needs a non-empty list of waypoints"
        for index, waypoint in enumerate(waypoints, start=1):
            if not isinstance(waypoint, Mapping):
                return f"waypoint {index} is not a set of coordinates"
            reason = self._point_violation(waypoint)
            if reason is not None:
                return f"waypoint {index}: {reason}"
        return None

    def _point_violation(self, point: Mapping[str, Any]) -> str | None:
        latitude = _number(point.get("latitude_deg"))
        longitude = _number(point.get("longitude_deg"))
        if latitude is None or longitude is None:
            return "latitude_deg and longitude_deg must be numbers"
        height_reason = self._height_violation(
            point.get("relative_altitude_m"), "relative_altitude_m"
        )
        if height_reason is not None:
            return height_reason
        distance = distance_m(
            self.home_latitude_deg, self.home_longitude_deg, latitude, longitude
        )
        if distance > self.max_radius_m:
            return f"{distance:.1f} m from home, the limit is {self.max_radius_m:.1f} m"
        return None

    def _height_violation(self, value: Any, name: str) -> str | None:
        height = _number(value)
        if height is None:
            return f"{name} must be a number"
        if height < 0:
            return f"{name} is below the ground ({height} m)"
        if height > self.max_height_m:
            return (
                f"{name} is {height} m, the height limit is {self.max_height_m:.1f} m"
            )
        return None


def _number(value: Any) -> float | None:
    # bool is an int in Python: True must not pass as 1 m.
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance, haversine formula."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = phi2 - phi1
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))
