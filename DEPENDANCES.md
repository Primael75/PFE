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

## Group `agents`

Installed only on request (`uv sync --group agents`): the Agritech agent pod
(`src/agritech/agents/`), run by Fred v3.21.0, the version pinned in
`README.md`.

| Dependency | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| fred-sdk[agents] | ==4.6.13, from Git (below) | Apache-2.0 | Permissive | Agent definitions (`ReActAgentDefinition`, `MCPServerRef`), the version of Fred v3.21.0 |
| fred-runtime[app] | ==4.6.13, from Git (below) | Apache-2.0 | Permissive | Serves the agent pod (`create_agent_app`); the agent-pod chart 3.21.0 validates its configuration against this version |

**Source: Git, not PyPI.** Fred publishes its libraries to PyPI by hand,
independently of its release tags, and 4.6.13 has never been published (PyPI
stops at 4.5.10, older than Fred v3.17.0). `fred-pod`, `fred-core`,
`fred-sdk` and `fred-runtime` are therefore taken from the Fred repository at
the v3.21.0 release commit (`[tool.uv.sources]` in `pyproject.toml`, commit
`e97627ac36cbda4b65025ca55ce20be7f499203b`). This departs from the rule of
fred-deployment-factory that a committed lock never points at a checkout:
the source is a pinned commit, not a local path, but it is not PyPI either.
`uv sync` reads GitHub for these four packages. Switch back to PyPI once
4.6.13 is published there.

**fastapi.** `fred-core` pins `fastapi==0.139.0`, so the whole project, MCP
servers included, uses that version (one lock); it was 0.165.0 before.

**Note on LGPL.** Three packages brought by Fred's libraries are under weak
copyleft, used unmodified and imported dynamically: `psycopg` and
`psycopg-binary` (LGPL-3.0-only, Postgres driver of `fred-core`) and
`jwcrypto` (LGPL-3.0-or-later, through `python-keycloak`). Fred records them
as compliant on these terms in its `docs/swift/COPYLEFT-DEPENDENCIES.md`
(LICENSE-02 and LICENSE-03). Accepted here as transitive dependencies; the
general rule is left to ADR-0005.

**Packages brought by Fred's libraries**: 128, licences read in their
installed metadata on 2026-12-17 (full list: `uv tree --group agents`). All
permissive (MIT, BSD, Apache-2.0, PSF, CNRI-Python, Unlicense) except the
three LGPL packages above and two under MPL-2.0, file-level weak copyleft,
used unmodified: `meteorjson` (MPL-2.0 AND (Apache-2.0 OR MIT), through
langgraph-sdk and langsmith) and `tqdm` (MPL-2.0 AND MIT). `tokenizers`
declares no licence in its wheel; its repository (huggingface/tokenizers) is
Apache-2.0.

## External tools

Run as separate programs to build documents; not installed by uv and not
imported by our code.

| Tool | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| PlantUML, MIT build (`net.sourceforge.plantuml:plantuml-mit`) | 1.2026.10 | MIT | Permissive | Export the UML diagrams of `docs/uml/` (`scripts/render_uml.py`); the default PlantUML build is GPL, so only the MIT build is used |

## External services

Run as separate programs; not installed by uv and not imported by our code.

| Service | Version | Licence | Category | Reason |
| --- | --- | --- | --- | --- |
| Ollama | 0.40.25 | MIT | Permissive | Serves the local model on the cluster host (`chat.local.qwen`, `deploy/k3d/values.yaml`) and forwards the cloud model to Ollama Cloud (`chat.cloud.deepseek`) |
| Qwen3.5 4B, Q4_K_M (`qwen3.5:4b`, as `agritech-qwen3.5-4b`) | as pulled by Ollama | Apache-2.0 | Permissive | Local chat model of the agent pod, for development only; tried on the Markets agent |
| DeepSeek V4.1 Flash on Ollama Cloud (`deepseek-v4.1-flash:1214-cloud`) | 1214 tag | Weights: MIT for the 1017 release, 1214 to be confirmed; Ollama Cloud: paid per token | Permissive weights, paid hosted service | Default chat model of the agent pod (ADR-0002), benched on the Markets agent only; the questions leave the machine: no personal data |
