"""Mean growing-season temperature over the reference years (crop_suitability).

Usage, from the repository root (needs `uv sync --group rainfall`):
    uv run python scripts/era5_land_temperature.py --input <era5_land.nc> \
        --out <file.tif> [--profile config/zones/zone-a.yaml]

The input is one download from the Copernicus Climate Data Store (free
account), dataset "ERA5-Land monthly averaged data from 1950 to present"
(reanalysis-era5-land-monthly-means), with:
    product type: monthly averaged reanalysis; variable: 2m temperature;
    years: the reference years of the profile; months: all;
    time: 00:00; area: the zone with a margin of 0.2 degree
    (zone A, communes 0.77-3.86 E, 8.47-12.41 N: north 12.6, west 0.6,
    south 8.3, east 4.1);
    format: NetCDF or GRIB.
Keeps the months and years of the profile, averages them and converts
Kelvin to degrees Celsius. The output stays outside Git. Credit:
"Contains modified Copernicus Climate Change Service information".
"""

import argparse
import logging
from pathlib import Path

import numpy as np
import rasterio

from agritech.core.logging_config import configure_logging
from agritech.data.era5 import KELVIN, band_month
from agritech.sowing.zone_profile import DEFAULT_PROFILE, load_zone_profile

logger = logging.getLogger("era5_land_temperature")


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    args = parser.parse_args()

    settings = load_zone_profile(args.profile).crop_suitability
    if settings is None:
        raise SystemExit(f"{args.profile} has no crop_suitability section")
    years = range(settings.first_year, settings.last_year + 1)
    wanted = {(y, m) for y in years for m in settings.growing_season_months}
    with rasterio.open(args.input) as src:
        dataset_tags = src.tags()
        bands = [
            i for i in src.indexes if band_month(src.tags(i), dataset_tags) in wanted
        ]
        found = {band_month(src.tags(i), dataset_tags) for i in bands}
        if found != wanted:
            missing = sorted(wanted - found)
            raise SystemExit(f"months missing from {args.input.name}: {missing[:6]}...")
        cube = src.read(bands, masked=True).astype("float64").filled(np.nan)
        meta = {
            "driver": "GTiff",
            "crs": src.crs or "EPSG:4326",
            "transform": src.transform,
            "width": src.width,
            "height": src.height,
            "count": 1,
            "dtype": "float32",
            "nodata": np.nan,
        }
    mean = np.nanmean(cube, axis=0) - KELVIN
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(args.out, "w", **meta) as dst:
        dst.write(mean.astype("float32"), 1)
        dst.set_band_description(1, "mean 2 m temperature (degrees C)")
        dst.update_tags(
            source=settings.temperature.source.name,
            months=",".join(map(str, settings.growing_season_months)),
            years=f"{settings.first_year}-{settings.last_year}",
        )
    logger.info(
        "wrote %s: %d months averaged, %.1f to %.1f degrees C",
        args.out,
        len(bands),
        np.nanmin(mean),
        np.nanmax(mean),
    )


if __name__ == "__main__":
    main()
