"""Mean annual rainfall over the reference years, per CHIRPS pixel (crop_suitability).

Usage, from the repository root (needs `uv sync --group rainfall`):
    uv run python scripts/rainfall_normal.py --tif-dir <GeoTIFFs> --out <file.tif> \
        [--profile config/zones/zone-a.yaml]

Sums each year of the yearly CHIRPS exports (file names and reference years
from the profile), then averages the years. A pixel-year with a missing or
impossible day is left out of the mean, never counted as dry; the number of
years kept per pixel is written as band 2. The output stays outside Git.
"""

import argparse
import calendar
import logging
from pathlib import Path

import numpy as np
import rasterio

from agritech.core.logging_config import configure_logging
from agritech.data.chirps import MAX_PLAUSIBLE_MM
from agritech.sowing.zone_profile import DEFAULT_PROFILE, load_zone_profile

logger = logging.getLogger("rainfall_normal")


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tif-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    args = parser.parse_args()

    profile = load_zone_profile(args.profile)
    settings = profile.crop_suitability
    if settings is None:
        raise SystemExit(f"{args.profile} has no crop_suitability section")
    total = kept = meta = None
    for year in range(settings.first_year, settings.last_year + 1):
        path = args.tif_dir / profile.rainfall_file(year)
        with rasterio.open(path) as src:
            cube = src.read(masked=True).astype("float64").filled(np.nan)
            if meta is None:
                meta = src.meta | {"count": 2, "dtype": "float32", "nodata": np.nan}
        expected = 366 if calendar.isleap(year) else 365
        valid = np.isfinite(cube) & (cube >= 0) & (cube <= MAX_PLAUSIBLE_MM)
        complete = (cube.shape[0] == expected) & valid.all(axis=0)
        annual = np.where(valid, cube, 0.0).sum(axis=0)
        if total is None:
            total = np.zeros(annual.shape)
            kept = np.zeros(annual.shape, dtype=int)
        total += np.where(complete, annual, 0.0)
        kept += complete
        logger.info(
            "%d: %d bands, %d complete pixels", year, cube.shape[0], complete.sum()
        )
    mean = np.where(kept > 0, total / np.maximum(kept, 1), np.nan)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(args.out, "w", **meta) as dst:
        dst.write(np.stack([mean, kept]).astype("float32"))
        dst.set_band_description(1, "mean annual rainfall (mm)")
        dst.set_band_description(2, "complete years in the mean")
        dst.update_tags(
            source=profile.rainfall.name,
            years=f"{settings.first_year}-{settings.last_year}",
        )
    years = settings.last_year - settings.first_year + 1
    logger.info(
        "wrote %s: %.0f to %.0f mm, %d of %d pixels with all %d years",
        args.out,
        np.nanmin(mean),
        np.nanmax(mean),
        (kept == years).sum(),
        kept.size,
        years,
    )


if __name__ == "__main__":
    main()
