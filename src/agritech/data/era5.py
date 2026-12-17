"""ERA5-Land monthly means read through GDAL (NetCDF or GRIB), without xarray.

The Climate Data Store returns one band per month. GDAL tells the month of a
band by a time tag: GRIB_VALID_TIME (GRIB), or NETCDF_DIM_<dim> with the
units of <dim> in the dataset tags (NetCDF). See docs/data/era5-land.md.
"""

import re
from datetime import UTC, datetime, timedelta

KELVIN = 273.15

_UNITS = re.compile(r"(seconds|minutes|hours|days) since (\d{4}-\d{2}-\d{2})")
_STEP = {"seconds": 1, "minutes": 60, "hours": 3600, "days": 86400}


def band_month(band_tags: dict, dataset_tags: dict) -> tuple[int, int]:
    """(year, month) of one band, from the time tags GDAL gives it."""
    if "GRIB_VALID_TIME" in band_tags:
        return _month(int(re.findall(r"-?\d+", band_tags["GRIB_VALID_TIME"])[0]))
    for key, value in band_tags.items():
        if not key.startswith("NETCDF_DIM_") or "time" not in key:
            continue
        dim = key.removeprefix("NETCDF_DIM_")
        units = dataset_tags.get(f"{dim}#units", "seconds since 1970-01-01")
        match = _UNITS.search(units)
        if match is None:
            raise ValueError(f"unknown time units: {units}")
        origin = datetime.fromisoformat(match.group(2)).replace(tzinfo=UTC)
        seconds = float(value) * _STEP[match.group(1)]
        return _month_of(origin + timedelta(seconds=seconds))
    raise ValueError(f"no time tag in {sorted(band_tags)}")


def _month(epoch_seconds: int) -> tuple[int, int]:
    return _month_of(datetime.fromtimestamp(epoch_seconds, UTC))


def _month_of(moment: datetime) -> tuple[int, int]:
    return moment.year, moment.month
