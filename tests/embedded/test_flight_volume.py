import pytest

from agritech.embedded.flight_volume import FlightVolume

HOME = (9.3370, 2.6300)
# One degree of latitude is about 111 km: 0.00009 degrees is about 10 m.
TEN_METRES_NORTH = (HOME[0] + 0.00009, HOME[1])
FIFTY_METRES_NORTH = (HOME[0] + 0.00045, HOME[1])


@pytest.fixture
def volume() -> FlightVolume:
    return FlightVolume(
        home_latitude_deg=HOME[0],
        home_longitude_deg=HOME[1],
        max_radius_m=20.0,
        max_height_m=3.0,
    )


def goto(position: tuple[float, float], height_m: float) -> dict:
    return {
        "latitude_deg": position[0],
        "longitude_deg": position[1],
        "relative_altitude_m": height_m,
    }


def test_takeoff_inside_the_height_limit_is_allowed(volume):
    assert volume.violation("takeoff", {"altitude_m": 2.5}) is None


def test_takeoff_above_the_height_limit_is_a_violation(volume):
    reason = volume.violation("takeoff", {"altitude_m": 10.0})

    assert reason is not None
    assert "3.0 m" in reason


def test_takeoff_without_an_altitude_is_a_violation(volume):
    # mavlink-mcp falls back to 10 m when the altitude is omitted.
    assert volume.violation("takeoff", {}) is not None


def test_goto_inside_the_volume_is_allowed(volume):
    assert volume.violation("goto_location", goto(TEN_METRES_NORTH, 2.0)) is None


def test_goto_outside_the_radius_is_a_violation(volume):
    reason = volume.violation("goto_location", goto(FIFTY_METRES_NORTH, 2.0))

    assert reason is not None
    assert "from home" in reason


def test_goto_above_the_height_limit_is_a_violation(volume):
    assert volume.violation("goto_location", goto(TEN_METRES_NORTH, 8.0)) is not None


def test_goto_below_the_ground_is_a_violation(volume):
    assert volume.violation("goto_location", goto(TEN_METRES_NORTH, -1.0)) is not None


@pytest.mark.parametrize(
    "missing", ["latitude_deg", "longitude_deg", "relative_altitude_m"]
)
def test_goto_with_a_missing_coordinate_is_a_violation(volume, missing):
    parameters = goto(TEN_METRES_NORTH, 2.0)
    del parameters[missing]

    assert volume.violation("goto_location", parameters) is not None


@pytest.mark.parametrize("bad", ["2", None, True, float("nan"), float("inf")])
def test_goto_with_a_non_numeric_height_is_a_violation(volume, bad):
    assert volume.violation("goto_location", goto(TEN_METRES_NORTH, bad)) is not None


def test_mission_inside_the_volume_is_allowed(volume):
    waypoints = [goto(TEN_METRES_NORTH, 2.0), goto(HOME, 1.5)]

    assert volume.violation("fly_mission", {"waypoints": waypoints}) is None


def test_mission_with_one_waypoint_outside_names_that_waypoint(volume):
    waypoints = [goto(TEN_METRES_NORTH, 2.0), goto(FIFTY_METRES_NORTH, 2.0)]

    reason = volume.violation("fly_mission", {"waypoints": waypoints})

    assert reason is not None
    assert "waypoint 2" in reason


@pytest.mark.parametrize("waypoints", [[], None, "x", [1]])
def test_mission_without_valid_waypoints_is_a_violation(volume, waypoints):
    assert volume.violation("fly_mission", {"waypoints": waypoints}) is not None


@pytest.mark.parametrize(
    "action", ["arm", "disarm", "land", "hold", "return_to_launch"]
)
def test_actions_without_a_position_have_no_volume_check(volume, action):
    assert volume.violation(action, {}) is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_radius_m": 0.0, "max_height_m": 3.0},
        {"max_radius_m": 20.0, "max_height_m": -1.0},
        {"max_radius_m": float("nan"), "max_height_m": 3.0},
    ],
)
def test_a_volume_needs_positive_limits(kwargs):
    with pytest.raises(ValueError):
        FlightVolume(home_latitude_deg=HOME[0], home_longitude_deg=HOME[1], **kwargs)
