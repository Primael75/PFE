"""Call the crop_suitability MCP tool once, without Fred, and print its result and time.

Usage, from the repository root (needs `uv sync --group rainfall`):
    uv run --group rainfall python scripts/call_crop_suitability.py --commune Kandi

By default it reads the real samples of tests/sowing/data around Kandi (the
three maps and the Kandi polygon). Pass --maps-dir and --boundaries-dir for
the maps of the whole zone (src/agritech/sowing/README.md).
"""

import argparse
import asyncio
import logging
import os
import sys
import time
from pathlib import Path

from fastmcp import Client

from agritech.core.logging_config import configure_logging

SAMPLES = Path(__file__).resolve().parents[1] / "tests" / "sowing" / "data"
logger = logging.getLogger("call_crop_suitability")


async def call(commune: str) -> None:
    # Imported after the environment is set: the server reads it on use.
    from agritech.sowing import mcp_server

    async with Client(mcp_server.mcp) as client:
        for attempt in ("first call", "second call"):
            started = time.perf_counter()
            result = await client.call_tool(
                "crop_suitability", {"commune": commune}, raise_on_error=False
            )
            logger.info("%s: %.3f s", attempt, time.perf_counter() - started)
    # The result is the script's output, for the reader: stdout, not a log.
    sys.stdout.write(result.content[0].text + "\n")


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commune", required=True)
    parser.add_argument("--maps-dir", type=Path, default=SAMPLES / "suitability")
    parser.add_argument("--boundaries-dir", type=Path, default=SAMPLES / "boundaries")
    args = parser.parse_args()
    os.environ["AGRITECH_SUITABILITY_DIR"] = str(args.maps_dir)
    os.environ["AGRITECH_BOUNDARIES_DIR"] = str(args.boundaries_dir)
    asyncio.run(call(args.commune))


if __name__ == "__main__":
    main()
