# Dependencies

Every runtime dependency, with its licence. See the licence policy in
`AGENTS.md`.

| Dependency | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| pydantic | >=2,<3 | MIT | Permissive | Common output format of MCP tools (`SourcedValue`), with validation |
| fastmcp | >=4.1.3,<5 | Apache-2.0 | Permissive | MCP server framework, same constraint as Fred's Knowledge Flow |
| mcp | >=2.3.0,<3 | MIT | Permissive | MCP protocol SDK, same constraint as Fred's Knowledge Flow |
| fastapi | unconstrained (to align with Knowledge Flow) | MIT | Permissive | Case B of the template: an API route also exposed as an MCP tool |
| uvicorn | unconstrained (to align with Knowledge Flow) | BSD-3-Clause | Permissive | ASGI server that runs MCP servers over streamable HTTP |
| httpx2 | >=2.16,<3 | BSD-3-Clause | Permissive | Photo example (H-T4): download a photo from Fred's Knowledge Flow. HTTP client already used by fastmcp and mcp; declared because the code imports it |
| pyyaml | >=6,<7 | MIT | Permissive | Read the zone profiles (`config/zones/`): the Sowing tools read them on every call (EF-01) |

## Group `diagnosis`

Installed only on request (`uv sync --group diagnosis`); CI installs it to
run the photo data and diagnosis tests. torch and torchvision come from the
PyTorch CPU index (`[tool.uv.index]` in `pyproject.toml`).

| Dependency | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| numpy | >=2.5,<3 | BSD-3-Clause | Permissive | Photo dataset preparation: visual fingerprints and near-duplicate search |
| pillow | >=13,<14 | MIT-CMU | Permissive | Photo dataset preparation: decode each image, detect unreadable files |
| torch | >=2.15,<3, CPU build | BSD-3-Clause | Permissive | Photo diagnosis: train and run the baseline model |
| torchvision | >=0.29,<1, CPU build | BSD-3-Clause | Permissive | Photo diagnosis: MobileNetV3-Large architecture and image transforms |

## Group `rainfall`

Installed only on request (`uv sync --group rainfall`); CI installs it to
run the CHIRPS and Sowing tests. The `onset_date` server needs it.

| Dependency | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| rasterio | >=1.4,<2 | BSD-3-Clause | Permissive, see note | Read the CHIRPS GeoTIFFs exported from Earth Engine and rasterise the commune polygons |
| numpy | >=2.5,<3 | BSD-3-Clause | Permissive | Average the pixels of each commune, count missing and impossible values |
| xclim | >=1.0,<2 | Apache-2.0 | Permissive | Season onset (`rain_season`), as the sprint 2 plan asks for `onset_date` |
| xarray | >=2025.1 | Apache-2.0 | Permissive | Daily rainfall series handed to xclim; declared because the code imports it |
| pandas | >=2.2,<4 | BSD-3-Clause | Permissive | Date axis of the series handed to xclim; declared because the code imports it |

**Packages brought by xclim**, licences read in their installed metadata
on 2026-11-28, all permissive: scipy, scikit-learn, dask, numba, numbagg,
pint, joblib, threadpoolctl, toolz, partd, cloudpickle, python-dateutil,
flexcache, flexparser, boltons (BSD); llvmlite (BSD-2-Clause and
Apache-2.0 with LLVM exception); pyarrow, cf-xarray, tzdata (Apache-2.0);
cftime, narwhals, yamale (MIT); locket (BSD-2-Clause). As for rasterio, the
scipy wheels bundle a native OpenBLAS library; this falls under the same
ADR-0005 question on bundled native libraries.

**Note on rasterio.** Its binary wheels bundle GDAL (MIT) and native
libraries loaded dynamically, some under weak copyleft: GEOS and libiconv
(LGPL), spatialite and freexl (MPL/GPL/LGPL tri-licence). No code of ours
links to them directly. Whether dynamically loaded LGPL libraries fit the
licence policy is left to ADR-0005, still a draft. Fallback if refused:
tifffile and imagecodecs (BSD-3-Clause), which read the same values.
## External tools

Run as separate programs to build documents; not installed by uv and not
imported by our code.

| Tool | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| PlantUML, MIT build (`net.sourceforge.plantuml:plantuml-mit`) | 1.2026.10 | MIT | Permissive | Export the UML diagrams of `docs/uml/` (`scripts/render_uml.py`); the default PlantUML build is GPL, so only the MIT build is used |
