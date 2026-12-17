"""Value of a GeoTIFF at a point given in latitude and longitude.

Used by crop_suitability for the soil pH (iSDAsoil, Web Mercator) and the
rainfall and temperature normals (latitude-longitude grids).
"""

import math
from collections.abc import Sequence
from pathlib import Path

import rasterio
from rasterio.warp import transform


def read_point(
    path: Path, latitude: float, longitude: float, bands: Sequence[int] = (1,)
) -> list[float | None]:
    """One value per band; None outside the grid or where it holds no data."""
    with rasterio.open(path) as src:
        xs, ys = transform("EPSG:4326", src.crs, [longitude], [latitude])
        x, y = xs[0], ys[0]
        left, bottom, right, top = src.bounds
        if not (left <= x < right and bottom < y <= top):
            return [None] * len(bands)
        values = next(src.sample([(x, y)], indexes=list(bands)))
        nodata = src.nodata
    return [_value(v, nodata) for v in values]


def _value(value: float, nodata: float | None) -> float | None:
    value = float(value)
    if math.isnan(value) or (nodata is not None and value == nodata):
        return None
    return value
