"""crop_suitability: EcoCrop scores, the 10 cases computed by hand (CA-04), the tool."""

import csv
from datetime import date
from pathlib import Path

import pytest

pytest.importorskip("rasterio")

import numpy as np
import rasterio
from fastmcp import Client
from rasterio.transform import from_origin
from rasterio.warp import transform as project

from agritech.core.tool_output import Source
from agritech.data.era5 import band_month
from agritech.data.point_raster import read_point
from agritech.sowing import mcp_server
from agritech.sowing.suitability import (
    Conditions,
    Layer,
    Range,
    crop_score,
    factor_range,
    factor_score,
    load_requirements,
    suitability_values,
)

DATA = Path(__file__).parent / "data"
CROPS = load_requirements()
MAIZE = CROPS["maize"].soil_ph  # 4.5, 5.0, 7.0, 8.5


def hand_cases() -> list[dict]:
    with open(DATA / "suitability_cases.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# The 10 cases computed by hand


@pytest.mark.parametrize("case", hand_cases(), ids=lambda c: f"case-{c['case']}")
def test_hand_computed_case(case):
    conditions = Conditions(
        soil_ph=float(case["soil_ph"]),
        soil_ph_sd=float(case["soil_ph_sd"]),
        rainfall_mm=float(case["rainfall_mm"]),
        temperature_c=float(case["temperature_c"]),
    )
    result = crop_score(conditions, CROPS[case["crop"]])
    assert result.score == pytest.approx(float(case["score"]), abs=1e-4)
    assert result.low == pytest.approx(float(case["low"]), abs=1e-4)
    assert result.high == pytest.approx(float(case["high"]), abs=1e-4)
    expected = tuple(case["limiting"].split()) if case["limiting"] else ()
    assert result.limiting == expected


def test_ten_cases_cover_the_four_crops():
    cases = hand_cases()
    assert len(cases) == 10
    assert {c["crop"] for c in cases} == set(CROPS)


# Factor score


@pytest.mark.parametrize(
    ("ph", "expected"),
    [
        (4.0, 0.0),  # below the absolute minimum
        (4.5, 0.0),  # at the absolute minimum
        (4.75, 0.5),
        (5.0, 1.0),  # optimal range, ends included
        (7.0, 1.0),
        (7.75, 0.5),
        (8.5, 0.0),
        (9.0, 0.0),
    ],
)
def test_factor_score_on_the_maize_ph_range(ph, expected):
    assert factor_score(ph, MAIZE) == pytest.approx(expected)


def test_factor_range_reaches_the_optimum_inside_the_interval():
    # pH 4.8 to 7.2: both ends below 1, the optimum lies between them.
    assert factor_range(4.8, 7.2, MAIZE) == pytest.approx((0.6, 1.0))
    assert factor_range(4.6, 4.9, MAIZE) == pytest.approx((0.2, 0.8))


def test_range_must_be_ordered():
    with pytest.raises(ValueError):
        Range(absolute_min=5, optimal_min=4, optimal_max=7, absolute_max=8)


def test_two_factors_at_the_same_score_are_both_limiting():
    # Maize: pH 4.75 and rain 1500 mm both give 0.5.
    conditions = Conditions(
        soil_ph=4.75, soil_ph_sd=0.0, rainfall_mm=1500, temperature_c=25
    )
    assert crop_score(conditions, CROPS["maize"]).limiting == (
        "soil_ph",
        "rainfall_mm",
    )


def test_requirements_come_from_ecocrop_yaml():
    assert set(CROPS) == {"maize", "sorghum", "cassava", "cowpea"}
    assert CROPS["sorghum"].rainfall_ecocrop_id == 1982
    assert CROPS["maize"].rainfall_ecocrop_id is None
    assert CROPS["cassava"].temperature_c.optimal_max == 29


# Output format


LAYERS = {
    "soil_ph": Layer(Source(name="iSDAsoil"), date(2021, 4, 22)),
    "rainfall_mm": Layer(Source(name="CHIRPS"), date(2010, 12, 31)),
    "temperature_c": Layer(Source(name="ERA5-Land"), date(2010, 12, 31)),
}


def test_values_give_the_conditions_then_one_score_per_crop():
    conditions = Conditions(
        soil_ph=4.8, soil_ph_sd=0.3, rainfall_mm=1050.4, temperature_c=27.26
    )
    values = suitability_values(conditions, CROPS, LAYERS)
    ph, rain, temperature, *scores = values
    assert (ph.value, ph.unit, ph.uncertainty.low, ph.uncertainty.high) == (
        4.8,
        "pH",
        4.5,
        5.1,
    )
    assert (rain.value, rain.unit, rain.source.name) == (1050, "mm/year", "CHIRPS")
    assert (temperature.value, temperature.unit) == (27.3, "degrees C")
    assert [s.crop for s in scores] == ["maize", "sorghum", "cassava", "cowpea"]
    maize = scores[0]
    assert (maize.value, maize.unit, maize.limiting) == (0.6, "score 0-1", ["soil_ph"])
    assert (maize.uncertainty.low, maize.uncertainty.high) == (0.0, 1.0)
    assert maize.as_of == date(2021, 4, 22)  # the newest map
    assert "record 2175" in maize.source.name
    assert "record 1982" in scores[1].source.name  # sorghum rainfall


# Reading a map at a point


def write_map(path, values, crs, west, north, size, nodata=np.nan):
    values = np.asarray(values, dtype="float32")
    if values.ndim == 2:
        values = values[np.newaxis]
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=values.shape[2],
        height=values.shape[1],
        count=values.shape[0],
        dtype="float32",
        crs=crs,
        transform=from_origin(west, north, size, size),
        nodata=nodata,
    ) as dst:
        dst.write(values)
    return path


def test_read_point_in_latitude_longitude(tmp_path):
    path = write_map(
        tmp_path / "rain.tif",
        [[1000, 1100], [np.nan, 1300]],
        "EPSG:4326",
        2.0,
        10.0,
        0.5,
    )
    assert read_point(path, 9.9, 2.1) == [1000.0]
    assert read_point(path, 9.9, 2.6) == [1100.0]
    assert read_point(path, 9.4, 2.1) == [None]  # no data
    assert read_point(path, 12.0, 2.1) == [None]  # outside the map


def test_read_point_in_web_mercator(tmp_path):
    # iSDAsoil maps are in EPSG:3857: the point is projected first.
    x, y = 290000.0, 1050000.0  # near 2.6 E, 9.4 N
    path = write_map(tmp_path / "ph.tif", [[[6.4]], [[0.3]]], "EPSG:3857", x, y, 1000.0)
    with rasterio.open(path) as src:
        assert src.count == 2
    lon, lat = project("EPSG:3857", "EPSG:4326", [x + 500], [y - 500])
    assert read_point(path, lat[0], lon[0], (1, 2)) == pytest.approx([6.4, 0.3])


# ERA5-Land band months


def test_band_month_from_grib_and_netcdf_tags():
    assert band_month({"GRIB_VALID_TIME": "362793600"}, {}) == (1981, 7)
    # NetCDF from the new Climate Data Store: seconds since 1970.
    tags = {"valid_time#units": "seconds since 1970-01-01"}
    assert band_month({"NETCDF_DIM_valid_time": "362793600"}, tags) == (1981, 7)
    # Older NetCDF: hours since 1900.
    tags = {"time#units": "hours since 1900-01-01 00:00:00.0"}
    assert band_month({"NETCDF_DIM_time": "711480"}, tags) == (1981, 3)


def test_band_month_without_time_is_an_error():
    with pytest.raises(ValueError):
        band_month({"STATISTICS_MEAN": "1"}, {})


# MCP tool


@pytest.fixture
def maps(tmp_path, monkeypatch):
    # One map per condition over 2-4 E, 9-12 N; pH 4.8 +- 0.3 everywhere.
    shape = (3, 2)
    write_map(
        tmp_path / "isdasoil_ph_0_20_zone_a.tif",
        [np.full(shape, 4.8), np.full(shape, 0.3)],
        "EPSG:4326",
        2.0,
        12.0,
        1.0,
    )
    write_map(
        tmp_path / "chirps_v3_annual_mean_1981_2010.tif",
        np.full(shape, 1050.0),
        "EPSG:4326",
        2.0,
        12.0,
        1.0,
    )
    write_map(
        tmp_path / "era5_land_t2m_may_oct_1981_2010.tif",
        np.full(shape, 27.0),
        "EPSG:4326",
        2.0,
        12.0,
        1.0,
    )
    monkeypatch.setenv("AGRITECH_SUITABILITY_DIR", str(tmp_path))
    monkeypatch.setenv("AGRITECH_BOUNDARIES_DIR", str(DATA / "boundaries"))
    monkeypatch.delenv("AGRITECH_ZONE_PROFILE", raising=False)
    return tmp_path


async def call(**arguments):
    async with Client(mcp_server.mcp) as client:
        return await client.call_tool(
            "crop_suitability", arguments, raise_on_error=False
        )


@pytest.mark.anyio
async def test_tool_at_a_point(maps):
    result = await call(latitude=10.5, longitude=2.5)
    values = result.structured_content["values"]
    assert [v["kind"] for v in values[:3]] == [
        "soil_ph",
        "rainfall_mm",
        "temperature_c",
    ]
    maize = values[3]
    assert (maize["crop"], maize["value"], maize["limiting"]) == (
        "maize",
        0.6,
        ["soil_ph"],
    )
    text = result.content[0].text
    assert "not a yield" in text
    assert "iSDAsoil" in text and "CHIRPS" in text and "ERA5-Land" in text


@pytest.mark.anyio
async def test_tool_for_a_commune_uses_its_centre(maps):
    # Kandi, the only polygon of the test boundaries file.
    result = await call(commune="kandi")
    assert not result.is_error
    assert "Kandi (centre of the commune" in result.content[0].text


@pytest.mark.anyio
async def test_point_outside_the_maps_is_an_error(maps):
    result = await call(latitude=6.4, longitude=2.4)  # Cotonou
    assert result.is_error
    assert "No soil pH, rainfall, temperature" in result.content[0].text


@pytest.mark.anyio
async def test_map_not_prepared_is_an_error(maps):
    (maps / "era5_land_t2m_may_oct_1981_2010.tif").unlink()
    result = await call(latitude=10.5, longitude=2.5)
    assert result.is_error
    assert "era5_land_t2m_may_oct_1981_2010.tif" in result.content[0].text


@pytest.mark.anyio
async def test_commune_and_point_together_is_an_error(maps):
    result = await call(commune="Kandi", latitude=11.1, longitude=2.9)
    assert result.is_error
    assert "not both" in result.content[0].text


@pytest.mark.anyio
async def test_unknown_commune_is_an_error(maps):
    result = await call(commune="Cotonou")
    assert result.is_error
    assert "not a commune of zone zone-a" in result.content[0].text


@pytest.mark.anyio
async def test_tool_on_the_real_kandi_samples(monkeypatch):
    # Values of the README example (zone maps of 2026-12-17, cut around Kandi).
    monkeypatch.setenv("AGRITECH_SUITABILITY_DIR", str(DATA / "suitability"))
    monkeypatch.setenv("AGRITECH_BOUNDARIES_DIR", str(DATA / "boundaries"))
    monkeypatch.delenv("AGRITECH_ZONE_PROFILE", raising=False)
    result = await call(commune="Kandi")
    ph, rain, temperature, *scores = result.structured_content["values"]
    assert (ph["value"], ph["uncertainty"]) == (6.0, {"low": 5.9, "high": 6.1})
    assert (rain["value"], temperature["value"]) == (1033, 27.3)
    assert [(s["crop"], s["value"], s["limiting"]) for s in scores] == [
        ("maize", 1.0, []),
        ("sorghum", 0.98, ["rainfall_mm"]),
        ("cassava", 1.0, []),
        ("cowpea", 1.0, []),
    ]
    assert ph["as_of"] == "2021-04-22" and rain["as_of"] == "2010-12-31"
