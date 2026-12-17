"""Soil pH of a zone, cut once from the open iSDAsoil maps (crop_suitability).

Usage, from the repository root (needs `uv sync --group rainfall`):
    uv run python scripts/isdasoil_ph_crop.py \
        --boundaries <geoBoundaries-BEN-ADM2.geojson> --out <file.tif> \
        [--profile config/zones/zone-a.yaml]

Reads only the window of the zone's communes from the public cloud-optimised
GeoTIFF (no account, docs/data/isdasoil.md), and writes two bands in pH
units: the predicted mean and the standard deviation at 0-20 cm. The output
stays outside Git; its path goes in AGRITECH_SUITABILITY_DIR.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

from agritech.core.logging_config import configure_logging
from agritech.data.chirps import read_communes
from agritech.sowing.zone_profile import DEFAULT_PROFILE, load_zone_profile

logger = logging.getLogger("isdasoil_ph_crop")

PH_URL = "/vsicurl/https://isdasoil.s3.amazonaws.com/soil_data/ph/ph.tif"
# Bands of ph.tif (ph.json): mean_0_20, mean_20_50, stdev_0_20, stdev_20_50.
MEAN_0_20, STDEV_0_20 = 1, 3
# Back-transformation given in ph.json: "x/10"; 255 is the no-data value.
SCALE = 10.0
# A margin keeps the commune edges inside the window, in degrees.
MARGIN = 0.05


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundaries", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    args = parser.parse_args()

    profile = load_zone_profile(args.profile)
    shapes = read_communes(args.boundaries, list(profile.communes))
    west, south, east, north = _bounds(shapes.values())
    with rasterio.open(PH_URL) as src:
        bounds = transform_bounds(
            "EPSG:4326",
            src.crs,
            west - MARGIN,
            south - MARGIN,
            east + MARGIN,
            north + MARGIN,
        )
        window = from_bounds(*bounds, transform=src.transform).round_offsets()
        window = window.round_lengths()
        logger.info("reading %d x %d pixels", window.width, window.height)
        raw = src.read((MEAN_0_20, STDEV_0_20), window=window)
        nodata = src.nodata
        meta = {
            "driver": "GTiff",
            "crs": src.crs,
            "transform": src.window_transform(window),
            "width": window.width,
            "height": window.height,
            "count": 2,
            "dtype": "float32",
            "nodata": np.nan,
            "compress": "deflate",
            "tiled": True,
        }
    values = np.where(raw == nodata, np.nan, raw / SCALE).astype("float32")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(args.out, "w", **meta) as dst:
        dst.write(values)
        dst.set_band_description(1, "pH (H2O), predicted mean, 0-20 cm")
        dst.set_band_description(2, "pH (H2O), standard deviation, 0-20 cm")
        dst.update_tags(
            source="iSDAsoil, soil_data/ph/ph.tif (iSDA, CC BY 4.0)",
            url="https://registry.opendata.aws/isdasoil/",
            back_transformation="x/10",
        )
    valid = np.isfinite(values[0])
    logger.info(
        "wrote %s: %d valid pixels of %d, pH %.1f to %.1f",
        args.out,
        valid.sum(),
        valid.size,
        np.nanmin(values[0]),
        np.nanmax(values[0]),
    )


def _bounds(shapes) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for shape in shapes:
        for ring in _rings(shape):
            xs += [p[0] for p in ring]
            ys += [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def _rings(shape: dict):
    coords = shape["coordinates"]
    polygons = coords if shape["type"] == "MultiPolygon" else [coords]
    for polygon in polygons:
        yield from polygon


if __name__ == "__main__":
    main()
